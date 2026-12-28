# -*- coding: UTF-8 -*-
# Sarvam AI assistant NVDA add-on
# Copyright (C) 2026 Sarvam AI assistant contributors
# This file is covered by the GNU General Public License v2.

"""Shared UI helpers: accessible pickers, message helpers and a reusable result
dialog with copy / save / send-to-Sarvam actions."""

import os

import wx
import gui
import addonHandler
from gui import guiHelper
import ui as nvdaUi

addonHandler.initTranslation()

from .. import constants
from .. import config
from .. import errors


def report(message):
	"""Speak a short status message via NVDA and braille."""
	try:
		nvdaUi.message(message)
	except Exception:
		pass


def beep(start):
	"""A short tone for recording: high when it starts, low when it stops.
	Speech is not used because the microphone would record it."""
	try:
		import tones
		tones.beep(880 if start else 440, 100)
	except Exception:
		pass


def make_closeable(dialog, cleanup=None):
	"""Guarantee a dialog can always be exited.

	- Pressing Escape anywhere in the dialog (including inside text boxes)
	  closes it.
	- Closing the dialog runs an optional ``cleanup`` callback and then
	  destroys the window, so focus returns to NVDA and the dialog does not
	  linger (which is what made earlier dialogs feel "stuck").
	"""
	def onCharHook(evt):
		if evt.GetKeyCode() == wx.WXK_ESCAPE:
			dialog.Close()
		else:
			evt.Skip()

	def onClose(evt):
		if cleanup:
			try:
				cleanup()
			except Exception:
				pass
		dialog.Destroy()

	dialog.Bind(wx.EVT_CHAR_HOOK, onCharHook)
	dialog.Bind(wx.EVT_CLOSE, onClose)


def error_dialog(parent, exc):
	"""Show an error to the user, tailored to the exception type."""
	if isinstance(exc, errors.SarvamError):
		msg = exc.message
		if exc.request_id:
			# Translators: appended to error dialogs; a support reference id.
			msg += "\n\n" + _("Reference: {rid}").format(rid=exc.request_id)
	else:
		msg = str(exc)
	gui.messageBox(msg, _("Sarvam AI - Error"), wx.OK | wx.ICON_ERROR, parent)


def batch_concurrency():
	"""How many work items to process at once, from Advanced settings (1x-10x)."""
	from .. import constants
	return constants.batch_multiplier_value(config.conf().get("batchConcurrency"))


def save_result(parent, text, default_name, as_docx=False, markdown=False):
	"""Show the standard Windows Save As dialog and write ``text``.

	``as_docx`` writes a Word document; when ``markdown`` is also true the text
	is treated as Markdown so headings, lists and tables become real Word
	structure (used for OCR / AI output). Unicode is always preserved and the
	dialog prompts before overwriting.
	"""
	from .. import docwriter
	if not (text or "").strip():
		report(_("Nothing to save"))
		return None
	if as_docx:
		wildcard = _("Word documents (*.docx)|*.docx")
	elif default_name.lower().endswith(".md"):
		wildcard = _("Markdown files (*.md)|*.md")
	else:
		wildcard = _("Text files (*.txt)|*.txt")
	with wx.FileDialog(
			parent, _("Save as"), defaultDir=default_output_folder(),
			defaultFile=default_name, wildcard=wildcard,
			style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fd:
		if fd.ShowModal() != wx.ID_OK:
			return None
		path = fd.GetPath()
	try:
		if as_docx:
			if markdown:
				docwriter.write_docx_from_markdown(text, path)
			else:
				docwriter.write_docx(text, path)
		else:
			docwriter.write_txt(text, path)
		report(_("Saved"))
		return path
	except Exception as e:  # noqa: BLE001
		error_dialog(parent, e)
		return None


def ask_save_path(parent, default_name, wildcard_text, title=None):
	"""Standard Save As dialog in the output folder; returns a path or None."""
	with wx.FileDialog(
			parent, title or _("Save as"), defaultDir=default_output_folder(),
			defaultFile=default_name, wildcard=wildcard_text,
			style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fd:
		if fd.ShowModal() != wx.ID_OK:
			return None
		return fd.GetPath()


class SaveBar:
	"""The "Download as" bar, hidden until a task succeeds.

	Every Sarvam feature follows the same rule: perform task -> show result ->
	only then reveal the download controls. The bar offers a format list
	(plain text, Word, Markdown, web page, rich text, Excel, CSV, JSON and,
	for timed transcripts, subtitles), a Download button that saves in the
	chosen format, and Copy. The last format used is remembered.
	"""

	def __init__(self, dialog, helper, get_text, base_name, markdown=False,
			include_md=False, formats=None, get_segments=None, title=None):
		from .. import exporter
		self._dialog = dialog
		self._get_text = get_text
		self._get_segments = get_segments
		self._base = base_name
		self._markdown = markdown
		self._title = title or base_name
		self._formats = list(formats or exporter.format_keys(include_tables=True,
			include_srt=bool(get_segments)))
		row = guiHelper.BoxSizerHelper(dialog, orientation=wx.HORIZONTAL)
		# Translators: label of the list of file formats a result can be saved in.
		self.formatCtrl = row.addLabeledControl(
			_("Download f&ormat:"), wx.Choice,
			choices=[_(exporter.label(f)) for f in self._formats])
		last = config.conf().get("exportFormat") or "docx"
		select_in_combo(self.formatCtrl, self._formats, last if last in self._formats else "docx")
		bar = guiHelper.ButtonHelper(wx.HORIZONTAL)
		# Translators: saves the result in the chosen format.
		self.downloadBtn = bar.addButton(dialog, label=_("&Download..."))
		self.downloadBtn.Bind(wx.EVT_BUTTON, self._onDownload)
		self.copyBtn = bar.addButton(dialog, label=_("&Copy"))
		self.copyBtn.Bind(wx.EVT_BUTTON, self._onCopy)
		row.addItem(bar)
		helper.addItem(row.sizer)
		self._controls = [self.formatCtrl, self.downloadBtn, self.copyBtn]
		# The label StaticText created by addLabeledControl must hide too.
		try:
			self._controls.append(self.formatCtrl.GetPrevSibling())
		except Exception:
			pass
		self.show(False)

	def show(self, visible):
		for b in self._controls:
			try:
				b.Show(visible)
			except Exception:
				pass
		self._dialog.Layout()
		try:
			self._dialog.Fit()
		except Exception:
			pass

	def focus(self):
		try:
			self.formatCtrl.SetFocus()
		except Exception:
			pass

	def selected_format(self):
		return self._formats[max(0, self.formatCtrl.GetSelection())]

	def _onDownload(self, evt):
		from .. import exporter
		text = self._get_text()
		if not (text or "").strip():
			report(_("Nothing to save"))
			return
		fmt = self.selected_format()
		ext = exporter.extension(fmt)
		path = ask_save_path(self._dialog, self._base + ext,
			"%s|*%s" % (_(exporter.label(fmt)), ext))
		if not path:
			return
		if not path.lower().endswith(ext):
			path += ext
		segments = self._get_segments() if self._get_segments else None
		try:
			exporter.export(text, path, fmt, title=self._title, segments=segments,
				markdown=self._markdown or fmt != "docx")
			config.conf()["exportFormat"] = fmt
			report(_("Saved {name}").format(name=os.path.basename(path)))
		except Exception as e:  # noqa: BLE001
			error_dialog(self._dialog, e)

	def _onCopy(self, evt):
		text = self._get_text()
		if text and wx.TheClipboard.Open():
			try:
				wx.TheClipboard.SetData(wx.TextDataObject(text))
				wx.TheClipboard.Flush()
			finally:
				wx.TheClipboard.Close()
			report(_("Copied"))
		else:
			report(_("Nothing to copy"))


def language_choices(include_auto=False, include_unknown=False, extended=False):
	"""Return parallel lists ``(labels, codes)`` for a language combo box.

	``extended`` adds the further scheduled Indian languages supported by
	Sarvam-Translate and speech to text (Assamese, Bodo, Urdu, ...).
	"""
	labels = []
	codes = []
	if include_auto:
		labels.append(_("Auto detect"))
		codes.append(constants.AUTO_DETECT)
	if include_unknown:
		labels.append(_("Auto detect (also handles mixed languages)"))
		codes.append("unknown")
	langs = constants.ALL_LANGUAGES if extended else constants.LANGUAGES
	for code, name in langs.items():
		labels.append("%s (%s)" % (name, code))
		codes.append(code)
	return labels, codes


def select_in_combo(combo, codes, wanted):
	"""Select the entry in ``combo`` whose code equals ``wanted``."""
	if wanted in codes:
		combo.SetSelection(codes.index(wanted))
	elif codes:
		combo.SetSelection(0)


def default_output_folder():
	folder = (config.conf().get("outputFolder") or "").strip()
	if folder and os.path.isdir(folder):
		return folder
	return _downloads()


def default_download_folder():
	folder = (config.conf().get("downloadFolder") or "").strip()
	if folder and os.path.isdir(folder):
		return folder
	return _downloads()


def _downloads():
	path = os.path.join(os.path.expanduser("~"), "Downloads")
	return path if os.path.isdir(path) else os.path.expanduser("~")


class ResultDialog(wx.Dialog):
	"""A generic, accessible dialog to present a block of text with actions.

	Actions offered: Copy to clipboard, Save to file, and optional
	Translate / Summarise with Sarvam (wired by the caller through callbacks).
	"""

	def __init__(self, parent, title, text, on_translate=None, on_summarize=None,
			save_ext=".txt"):
		super().__init__(parent, title=title,
			style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
		self._save_ext = save_ext
		helper = guiHelper.BoxSizerHelper(self, orientation=wx.VERTICAL)

		# Translators: label of the multiline results text box.
		self.textCtrl = helper.addLabeledControl(
			_("&Result:"), wx.TextCtrl,
			style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
			size=(600, 320))
		self.textCtrl.SetValue(text or "")

		btns = guiHelper.ButtonHelper(wx.HORIZONTAL)
		copyBtn = btns.addButton(self, label=_("&Copy"))
		copyBtn.Bind(wx.EVT_BUTTON, self._onCopy)
		saveBtn = btns.addButton(self, label=_("&Save..."))
		saveBtn.Bind(wx.EVT_BUTTON, self._onSave)
		if on_translate:
			trBtn = btns.addButton(self, label=_("&Translate with Sarvam"))
			trBtn.Bind(wx.EVT_BUTTON, lambda e: on_translate(self.textCtrl.GetValue()))
		if on_summarize:
			sumBtn = btns.addButton(self, label=_("Su&mmarise with Sarvam"))
			sumBtn.Bind(wx.EVT_BUTTON, lambda e: on_summarize(self.textCtrl.GetValue()))
		closeBtn = btns.addButton(self, id=wx.ID_CLOSE, label=_("Cl&ose"))
		closeBtn.Bind(wx.EVT_BUTTON, lambda e: self.Close())
		helper.addItem(btns)

		self.SetEscapeId(wx.ID_CLOSE)
		make_closeable(self)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		mainSizer.Add(helper.sizer, border=guiHelper.BORDER_FOR_DIALOGS, flag=wx.ALL)
		self.SetSizerAndFit(mainSizer)
		self.CentreOnScreen()
		self.textCtrl.SetFocus()

	def _onCopy(self, evt):
		if wx.TheClipboard.Open():
			try:
				wx.TheClipboard.SetData(wx.TextDataObject(self.textCtrl.GetValue()))
				wx.TheClipboard.Flush()
			finally:
				wx.TheClipboard.Close()
			report(_("Copied to clipboard"))

	def _onSave(self, evt):
		with wx.FileDialog(
				self, _("Save result"),
				defaultDir=default_output_folder(),
				wildcard=_("Text files (*.txt)|*.txt|All files (*.*)|*.*"),
				style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fd:
			if fd.ShowModal() != wx.ID_OK:
				return
			path = fd.GetPath()
		try:
			with open(path, "w", encoding="utf-8") as f:
				f.write(self.textCtrl.GetValue())
			report(_("Saved"))
		except Exception as e:
			error_dialog(self, e)

	def setText(self, text):
		self.textCtrl.SetValue(text or "")
