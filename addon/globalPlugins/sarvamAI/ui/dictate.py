# -*- coding: UTF-8 -*-
# Sarvam AI assistant NVDA add-on
# Copyright (C) 2026 Sarvam AI assistant contributors
# This file is covered by the GNU General Public License v2.

"""Dictate dialog: speak, and get text that is ready to send.

Speech to Text writes down what was said. Dictate writes what the speaker
meant: it drops "um" and false starts, keeps the corrected version, spells the
names you list your way, and can shape the result as a list, an email, a
summary or meeting minutes. Recordings can be up to 1 hour long.
"""

import os

import wx
import addonHandler
from gui import guiHelper

addonHandler.initTranslation()

from .. import constants
from .. import config
from .. import client
from .. import fileio
from .. import recorder
from .. import tasks
from . import common


class DictateDialog(wx.Dialog):

	def __init__(self, parent):
		# Translators: title of the Dictate dialog.
		super().__init__(parent, title=_("Sarvam AI - Dictate"),
			style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
		self._cli = client.SarvamClient(config)
		self._rec = recorder.MicRecorder("sarvamAIdictate")
		self._path = None
		conf = config.conf()
		helper = guiHelper.BoxSizerHelper(self, orientation=wx.VERTICAL)

		src = guiHelper.ButtonHelper(wx.HORIZONTAL)
		self.recordBtn = src.addButton(self, label=_("Start &recording"))
		self.recordBtn.Bind(wx.EVT_BUTTON, self.onRecordToggle)
		self.fileBtn = src.addButton(self, label=_("Choose audio &file..."))
		self.fileBtn.Bind(wx.EVT_BUTTON, self.onChooseFile)
		helper.addItem(src)
		self.sourceLabel = helper.addItem(wx.StaticText(self, label=_("Source: none selected")))

		labels, self._langCodes = common.language_choices(include_auto=True, extended=True)
		self.langCtrl = helper.addLabeledControl(_("Spoken la&nguage:"), wx.Choice, choices=labels)
		common.select_in_combo(self.langCtrl, self._langCodes, conf.get("dictateLanguage"))

		self._shapes = [s[0] for s in constants.DICTATE_SHAPES]
		# Translators: what Dictate should produce, e.g. plain text or an email.
		self.shapeCtrl = helper.addLabeledControl(_("&Write it as:"), wx.Choice,
			choices=[_(s[1]) for s in constants.DICTATE_SHAPES])
		common.select_in_combo(self.shapeCtrl, self._shapes, conf.get("dictateShape"))
		self.shapeCtrl.Bind(wx.EVT_CHOICE, self._onShape)
		self.customCtrl = helper.addLabeledControl(
			_("My &instruction (for example: a complaint letter to the bank):"), wx.TextCtrl)

		self._modes = [m[0] for m in constants.DICTATE_MODES]
		self.modeCtrl = helper.addLabeledControl(_("Scri&pt:"), wx.Choice,
			choices=[_(m[1]) for m in constants.DICTATE_MODES])
		common.select_in_combo(self.modeCtrl, self._modes, conf.get("dictateMode"))
		self._presets = [p[0] for p in constants.DICTATE_PRESETS]
		self.presetCtrl = helper.addLabeledControl(_("Tidy &up:"), wx.Choice,
			choices=[_(p[1]) for p in constants.DICTATE_PRESETS])
		common.select_in_combo(self.presetCtrl, self._presets, conf.get("dictatePreset"))

		self.vocabCtrl = helper.addLabeledControl(
			_("Names to spell &my way, separated by commas (optional):"), wx.TextCtrl)
		self.vocabCtrl.SetValue(conf.get("dictateVocabulary") or "")

		go = guiHelper.ButtonHelper(wx.HORIZONTAL)
		self.goBtn = go.addButton(self, label=_("Create &text"))
		self.goBtn.Bind(wx.EVT_BUTTON, self.onGo)
		helper.addItem(go)

		self.resultCtrl = helper.addLabeledControl(_("Fini&shed text:"), wx.TextCtrl,
			style=wx.TE_MULTILINE | wx.TE_RICH2, size=(600, 180))
		self.saveBar = common.SaveBar(self, helper,
			lambda: self.resultCtrl.GetValue(), "dictation", title=_("Dictation"))
		self.heardCtrl = helper.addLabeledControl(_("What was &heard:"), wx.TextCtrl,
			style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2, size=(600, 80))

		closeRow = guiHelper.ButtonHelper(wx.HORIZONTAL)
		closeBtn = closeRow.addButton(self, id=wx.ID_CLOSE, label=_("Cl&ose"))
		closeBtn.Bind(wx.EVT_BUTTON, lambda e: self.Close())
		helper.addItem(closeRow)

		self._onShape(None)
		self.goBtn.Enable(False)
		self.SetEscapeId(wx.ID_CLOSE)
		common.make_closeable(self, cleanup=self._cleanup)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		mainSizer.Add(helper.sizer, border=guiHelper.BORDER_FOR_DIALOGS, flag=wx.ALL)
		self.SetSizerAndFit(mainSizer)
		self.CentreOnScreen()
		self.recordBtn.SetFocus()

	def _shape(self):
		return constants.DICTATE_SHAPES[max(0, self.shapeCtrl.GetSelection())]

	def _onShape(self, evt):
		self.customCtrl.Enable(self._shape()[0] == "custom")

	# -- source ---------------------------------------------------------------
	def onChooseFile(self, evt):
		with wx.FileDialog(self, _("Open audio file"),
				wildcard=fileio.wildcard(_("Audio files"), list(constants.AUDIO_EXTENSIONS)),
				style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as fd:
			if fd.ShowModal() != wx.ID_OK:
				return
			self._path = fd.GetPath()
		self.sourceLabel.SetLabel(_("Source: {name}").format(name=os.path.basename(self._path)))
		self.goBtn.Enable(True)
		common.report(_("Audio file selected. Press Create text."))

	def onRecordToggle(self, evt):
		if not self._rec.recording:
			try:
				self._rec.start()
			except recorder.RecorderError as e:
				common.error_dialog(self, e)
				return
			self.recordBtn.SetLabel(_("&Stop recording"))
			common.beep(True)
			return
		self.recordBtn.SetLabel(_("Start &recording"))
		try:
			self._path = self._rec.stop()
		except recorder.RecorderError as e:
			common.error_dialog(self, e)
			return
		common.beep(False)
		self.sourceLabel.SetLabel(_("Source: microphone recording"))
		self.goBtn.Enable(True)
		common.report(_("Recording stopped. Press Create text."))

	# -- run ------------------------------------------------------------------
	def onGo(self, evt):
		path = self._path
		if not path or not os.path.isfile(path):
			common.report(_("Record something or choose an audio file first"))
			return
		key, _label, kind, instruction = self._shape()
		if key == "custom":
			instruction = self.customCtrl.GetValue().strip()
			if not instruction:
				common.report(_("Type your instruction first"))
				self.customCtrl.SetFocus()
				return
		conf = config.conf()
		conf["dictateLanguage"] = self._langCodes[max(0, self.langCtrl.GetSelection())]
		conf["dictateShape"] = key
		conf["dictateMode"] = self._modes[max(0, self.modeCtrl.GetSelection())]
		conf["dictatePreset"] = self._presets[max(0, self.presetCtrl.GetSelection())]
		conf["dictateVocabulary"] = self.vocabCtrl.GetValue().strip()
		kwargs = dict(
			language=conf["dictateLanguage"], mode=conf["dictateMode"],
			preset=conf["dictatePreset"], vocabulary=conf["dictateVocabulary"],
			rules=instruction if kind == "rules" else None,
			output_rules=instruction if kind == "output" else None)
		self.goBtn.Enable(False)
		self.saveBar.show(False)

		def ok(res):
			self.goBtn.Enable(True)
			self.resultCtrl.ChangeValue(res["text"])
			self.heardCtrl.ChangeValue(res["transcript"])
			if not res["text"]:
				common.report(_("No speech was found in the audio"))
				return
			self.saveBar.show(True)
			msg = _("Done, {n} characters.").format(n=len(res["text"]))
			if res["raw"]:
				msg += " " + _("Sarvam could not finish the text, so some or all of it is as it was heard.")
			common.report(msg)
			self.resultCtrl.SetFocus()

		def bad(exc):
			self.goBtn.Enable(True)
			common.error_dialog(self, exc)

		tasks.run_task(
			lambda cancel, progress: self._cli.dictate(path, cancel=cancel, progress=progress, **kwargs),
			on_success=ok, on_error=bad, title=_("Sarvam AI - Dictate"),
			message=_("Turning speech into text (recordings over 30 seconds take longer)..."),
			parent=self)

	def _cleanup(self):
		if self._rec.recording:
			self._rec.cancel()


class QuickDictation:
	"""Dictate into whatever field has the focus, without opening a window.

	The first press starts recording and the second stops it. The finished text
	is put on the clipboard and pasted if the focus has not moved meanwhile.
	"""

	def __init__(self):
		self._cli = client.SarvamClient(config)
		self._rec = recorder.MicRecorder("sarvamAIquick")
		self._busy = False

	def toggle(self):
		if self._busy:
			common.report(_("Still working on the last dictation"))
			return
		if not self._rec.recording:
			if not config.getApiKey():
				common.report(_("No Sarvam API key set. Open Sarvam AI settings and enter your key."))
				return
			try:
				self._rec.start()
			except recorder.RecorderError as e:
				common.report(_("Could not record: {err}").format(err=e))
				return
			# Only a tone: speech here would be recorded too.
			common.beep(True)
			return
		try:
			path = self._rec.stop()
		except recorder.RecorderError as e:
			common.report(_("Could not record: {err}").format(err=e))
			return
		common.beep(False)
		import api
		focus = api.getFocusObject()
		self._busy = True
		conf = config.conf()
		kwargs = dict(language=conf.get("dictateLanguage"), mode=conf.get("dictateMode"),
			preset=conf.get("dictatePreset"), vocabulary=conf.get("dictateVocabulary"))

		def work(cancel, progress):
			try:
				return self._cli.dictate(path, cancel=cancel, **kwargs)
			finally:
				try:
					os.remove(path)
				except OSError:
					pass

		def ok(res):
			self._busy = False
			self._insert(res["text"], focus)

		def bad(exc):
			self._busy = False
			common.report(getattr(exc, "message", None) or str(exc))

		tasks.run_task(work, on_success=ok, on_error=bad, with_progress=False)

	def _insert(self, text, focus):
		import api
		if not text:
			common.report(_("No speech was found in the audio"))
			return
		if not api.copyToClip(text):
			common.report(_("Could not copy the text to the clipboard"))
			return
		if api.getFocusObject() == focus:
			from keyboardHandler import KeyboardInputGesture
			KeyboardInputGesture.fromName("control+v").send()
			common.report(text)
		else:
			common.report(_("The focus moved, so the text is on the clipboard: {text}").format(text=text))

	def cancel(self):
		if self._rec.recording:
			self._rec.cancel()
