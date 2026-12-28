# -*- coding: UTF-8 -*-
# Sarvam AI assistant NVDA add-on
# Copyright (C) 2026 Sarvam AI assistant contributors
# This file is covered by the GNU General Public License v2.

"""The Sarvam AI settings category, shown inside NVDA's main Settings dialog."""

import os

import wx
import gui
import addonHandler
from gui import guiHelper
from gui.settingsDialogs import SettingsPanel

addonHandler.initTranslation()

from .. import constants
from .. import config
from .. import client
from .. import tasks
from .. import logger
from .. import models
from . import common


class SarvamSettingsPanel(SettingsPanel):
	# Translators: the title of the Sarvam AI settings category.
	title = _("Sarvam AI")

	def makeSettings(self, settingsSizer):
		conf = config.conf()
		sh = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)

		# --- Credentials ---------------------------------------------------
		# Translators: label for the API key field.
		self.apiKeyCtrl = sh.addLabeledControl(
			_("Sarvam API &key:"), wx.TextCtrl, style=wx.TE_PASSWORD)
		self.apiKeyCtrl.SetValue(config.getApiKey())

		keyBtns = guiHelper.ButtonHelper(wx.HORIZONTAL)
		self.validateBtn = keyBtns.addButton(self, label=_("&Validate key / Test connection"))
		self.validateBtn.Bind(wx.EVT_BUTTON, self.onTestConnection)
		self.showKeyBtn = keyBtns.addButton(self, label=_("Sho&w key"))
		self.showKeyBtn.Bind(wx.EVT_BUTTON, self.onShowKey)
		sh.addItem(keyBtns)

		# Translators: label for the API base URL (advanced) field.
		self.baseUrlCtrl = sh.addLabeledControl(_("API &base URL:"), wx.TextCtrl)
		self.baseUrlCtrl.SetValue(conf.get("baseUrl") or constants.DEFAULT_BASE_URL)

		# --- Text to speech ------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Text to speech")))
		self.ttsModelCtrl = self._modelChoice(sh, _("TTS &model:"), "tts", conf.get("ttsModel"))
		labels, self._langCodes = common.language_choices(include_auto=True)
		# Translators: default synthesis language ("Auto detect" detects the
		# language of the text, including code-mixed text, before synthesis).
		self.langCtrl = sh.addLabeledControl(_("Default &language:"), wx.Choice, choices=labels)
		common.select_in_combo(self.langCtrl, self._langCodes, conf.get("defaultLanguage") or constants.AUTO_DETECT)

		# bulbul:v3 supports pace and temperature only (pitch and loudness are
		# rejected by the API), so only those two are configurable.
		self.paceCtrl = self._spin_percent(
			# Translators: default speech speed, as a percentage.
			sh, _("Speech spee&d in percent, 100 is the voice's natural speed (50 to 200):"),
			conf.get("pace"), constants.PACE_RANGE)
		self.temperatureCtrl = self._spin_percent(
			# Translators: default expression level, as a percentage.
			sh, _("E&xpression in percent, 5 is flat and 100 is most lively:"),
			conf.get("ttsTemperature"), constants.TEMPERATURE_RANGE)
		self.sampleRateCtrl = self._choice(
			sh, _("Sample &rate (Hz):"), [str(r) for r in constants.TTS_SAMPLE_RATES], str(conf.get("sampleRate")))
		# Translators: checkbox to play synthesised audio automatically.
		self.autoPlayCtrl = sh.addItem(wx.CheckBox(self, label=_("&Play audio automatically after synthesis")))
		self.autoPlayCtrl.SetValue(bool(conf.get("autoPlayTts")))

		# --- Speech to text ------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Speech to text")))
		self.sttModelCtrl = self._modelChoice(sh, _("STT mo&del:"), "stt", conf.get("sttModel"))
		# Translators: checkbox controlling mixed-language transcription.
		self.codeSwitchCtrl = sh.addItem(wx.CheckBox(self, label=_(
			"When the audio language is Auto, keep &mixed-language speech as spoken "
			"(for example Kannada with English words)")))
		self.codeSwitchCtrl.SetValue(bool(conf.get("sttCodeSwitching")))

		# --- Translation ---------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Translation")))
		self.translateModelCtrl = self._modelChoice(sh, _("Translatio&n model:"), "translate", conf.get("translateModel"))
		srcLabels, self._srcCodes = common.language_choices(include_auto=True, extended=True)
		self.translateSrcCtrl = sh.addLabeledControl(_("Default so&urce language:"), wx.Choice, choices=srcLabels)
		common.select_in_combo(self.translateSrcCtrl, self._srcCodes, conf.get("translateSourceLang"))
		tgtLabels, self._tgtCodes = common.language_choices(extended=True)
		self.translateTgtCtrl = sh.addLabeledControl(_("Default targe&t language:"), wx.Choice, choices=tgtLabels)
		common.select_in_combo(self.translateTgtCtrl, self._tgtCodes, conf.get("translateTargetLang"))
		self.translateModeCtrl = self._choice(sh, _("Translation st&yle:"), constants.TRANSLATE_MODES, conf.get("translateMode"))

		# --- Chat ----------------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("AI Workforce, Agent and vision")))
		self.chatModelCtrl = self._modelChoice(sh, _("&Chat model:"), "chat", conf.get("chatModel"))
		self.visionModelCtrl = self._modelChoice(sh, _("V&ision model (images and screen):"), "vision", conf.get("visionModel"))
		self.maxTokensCtrl = self._spin_int(sh, _("Maximum response &length (tokens):"),
			conf.get("workforceMaxTokens"), 256, 32768)
		self.agentStepsCtrl = self._spin_int(sh, _("Agent maximum &steps per task:"),
			conf.get("agentMaxSteps"), 1, 20)

		# --- OCR -----------------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Documents and OCR (Sarvam Document AI)")))
		self.docEngineCtrl = self._modelChoice(sh, _("Document &engine:"), "doc", conf.get("docEngine"))
		self._ocrLangCodes = [constants.OCR_AUTO_LANGUAGE] + list(constants.OCR_LANGUAGES.keys())
		ocrLangLabels = [_("Auto detect")] + [
			"%s (%s)" % (name, code) for code, name in constants.OCR_LANGUAGES.items()]
		self.ocrLangCtrl = sh.addLabeledControl(_("Default OCR l&anguage:"), wx.Choice, choices=ocrLangLabels)
		common.select_in_combo(self.ocrLangCtrl, self._ocrLangCodes,
			conf.get("ocrLanguage") or constants.OCR_AUTO_LANGUAGE)
		self.ocrFormatCtrl = self._choice(
			sh, _("OCR output for&mat:"), constants.OCR_OUTPUT_FORMATS, conf.get("ocrOutputFormat"))

		# --- Folders -------------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Folders")))
		self.outputFolderCtrl, outBrowse = self._folder(sh, _("&Output folder:"), conf.get("outputFolder"))
		outBrowse.Bind(wx.EVT_BUTTON, lambda e: self._browseFolder(self.outputFolderCtrl))
		self.downloadFolderCtrl, dlBrowse = self._folder(sh, _("Do&wnload folder:"), conf.get("downloadFolder"))
		dlBrowse.Bind(wx.EVT_BUTTON, lambda e: self._browseFolder(self.downloadFolderCtrl))

		# --- Advanced ------------------------------------------------------
		sh.addItem(wx.StaticText(self, label=_("Advanced")))
		# Translators: checkbox to prefer streaming APIs where available.
		self.streamingCtrl = sh.addItem(wx.CheckBox(self, label=_("Enable &streaming where supported")))
		self.streamingCtrl.SetValue(bool(conf.get("streaming")))
		# Batch processing speed: how many pieces of work (long-text chunks,
		# multiple files) are processed at the same time.
		self.batchCtrl = self._choice(
			sh, _("&Batch processing speed:"),
			constants.BATCH_MULTIPLIERS, conf.get("batchConcurrency"))
		self.timeoutCtrl = self._spin_int(sh, _("Network t&imeout (seconds):"), conf.get("networkTimeout"), 5, 600)
		self.retriesCtrl = self._spin_int(sh, _("Max &retries:"), conf.get("maxRetries"), 0, 10)
		# Translators: proxy URL field.
		self.proxyCtrl = sh.addLabeledControl(_("Pro&xy URL (optional):"), wx.TextCtrl)
		self.proxyCtrl.SetValue(conf.get("proxyUrl") or "")
		# Translators: checkbox enabling verbose debug logging.
		self.debugCtrl = sh.addItem(wx.CheckBox(self, label=_("Enable &debug logging")))
		self.debugCtrl.SetValue(bool(conf.get("debugLogging")))
		# Translators: checkbox enabling update checks.
		self.updatesCtrl = sh.addItem(wx.CheckBox(self, label=_("Check for &add-on updates")))
		self.updatesCtrl.SetValue(bool(conf.get("checkForUpdates")))

		restore = sh.addItem(wx.Button(self, label=_("Restore &defaults")))
		restore.Bind(wx.EVT_BUTTON, self.onRestoreDefaults)

	# -- helpers ------------------------------------------------------------
	def _choice(self, sh, label, values, current):
		values = list(values)
		ctrl = sh.addLabeledControl(label, wx.Choice, choices=values)
		if current in values:
			ctrl.SetSelection(values.index(current))
		elif values:
			ctrl.SetSelection(0)
		ctrl._values = values
		return ctrl

	def _modelChoice(self, sh, label, service, current):
		"""A model combo showing friendly names but storing model ids."""
		catalogue = next(c for k, _l, c, _d, _k in models.SERVICES if k == service)
		ids = [m["id"] for m in catalogue]
		ctrl = sh.addLabeledControl(label, wx.Choice,
			choices=[models.label_of(service, i) for i in ids])
		common.select_in_combo(ctrl, ids, current)
		ctrl._values = ids
		return ctrl

	def _spin_int(self, sh, label, current, lo, hi):
		ctrl = sh.addLabeledControl(label, wx.SpinCtrl, min=lo, max=hi)
		try:
			ctrl.SetValue(int(current))
		except Exception:
			ctrl.SetValue(lo)
		return ctrl

	def _spin_percent(self, sh, label, current, rng):
		"""A fractional setting (e.g. 0.5 - 2.0) edited as a whole percentage.

		NVDA's guiHelper.associateElements() only knows how to lay out a
		specific set of control types (wx.Button, wx.Choice, wx.ComboBox,
		wx.Slider, wx.SpinCtrl, wx.TextCtrl). wx.SpinCtrlDouble is not one of
		them - and it is not a subclass of wx.SpinCtrl - so no layout branch
		matched and associateElements raised
		"UnboundLocalError: cannot access local variable 'sizer'", which
		prevented this settings panel from opening at all.

		Using wx.SpinCtrl with whole percentages keeps the control inside the
		supported set, so the label/control association, keyboard navigation,
		speech and braille reporting all work as NVDA expects. Percent also
		gives 1% steps (0.01), finer than the previous 0.05 increment, and
		matches how these values are presented in the Text to Speech dialog.
		"""
		lo, hi = rng
		ctrl = sh.addLabeledControl(
			label, wx.SpinCtrl, min=int(round(lo * 100)), max=int(round(hi * 100)))
		try:
			value = int(round(float(current) * 100))
		except (TypeError, ValueError):
			value = int(round(lo * 100))
		ctrl.SetValue(max(int(round(lo * 100)), min(int(round(hi * 100)), value)))
		return ctrl

	@staticmethod
	def _percent_to_fraction(ctrl):
		"""Read a percentage spin control back as a fraction."""
		return ctrl.GetValue() / 100.0

	def _folder(self, sh, label, current):
		row = guiHelper.BoxSizerHelper(self, orientation=wx.HORIZONTAL)
		ctrl = row.addLabeledControl(label, wx.TextCtrl)
		ctrl.SetValue(current or "")
		btn = row.addItem(wx.Button(self, label=_("&Browse...")))
		sh.addItem(row.sizer)
		return ctrl, btn

	def _browseFolder(self, ctrl):
		with wx.DirDialog(self, _("Choose a folder"), defaultPath=ctrl.GetValue() or "") as dd:
			if dd.ShowModal() == wx.ID_OK:
				ctrl.SetValue(dd.GetPath())

	# -- button handlers ----------------------------------------------------
	def onShowKey(self, evt):
		# Toggle visibility by swapping the control style is awkward in wx;
		# instead reveal the current text in a read-only message.
		key = self.apiKeyCtrl.GetValue()
		if not key:
			common.report(_("No key entered"))
			return
		gui.messageBox(key, _("Sarvam API key"), wx.OK | wx.ICON_INFORMATION, self)

	def onTestConnection(self, evt):
		# Persist the currently typed key/URL first so the test uses them.
		config.setApiKey(self.apiKeyCtrl.GetValue())
		config.conf()["baseUrl"] = self.baseUrlCtrl.GetValue().strip() or constants.DEFAULT_BASE_URL
		self.validateBtn.Enable(False)
		cli = client.SarvamClient(config)

		def work(cancel, progress):
			return cli.test_connection(cancel=cancel)

		def ok(result):
			self.validateBtn.Enable(True)
			gui.messageBox(result, _("Sarvam AI - Connection"), wx.OK | wx.ICON_INFORMATION, self)

		def bad(exc):
			self.validateBtn.Enable(True)
			common.error_dialog(self, exc)

		tasks.run_task(work, on_success=ok, on_error=bad,
			title=_("Sarvam AI"), message=_("Testing connection..."), parent=self)

	def onRestoreDefaults(self, evt):
		if gui.messageBox(
				_("Restore all Sarvam AI settings to their defaults? Your API key will be kept."),
				_("Restore defaults"), wx.YES | wx.NO | wx.ICON_QUESTION, self) != wx.YES:
			return
		key = config.getApiKey()
		config.restoreDefaults()
		config.setApiKey(key)
		# Rebuild the panel to reflect defaults.
		gui.messageBox(
			_("Defaults restored. Close and reopen this dialog to see all changes."),
			_("Restore defaults"), wx.OK | wx.ICON_INFORMATION, self)

	# -- persistence --------------------------------------------------------
	def isValid(self):
		url = self.baseUrlCtrl.GetValue().strip()
		if url and not (url.startswith("http://") or url.startswith("https://")):
			gui.messageBox(
				_("The API base URL must start with http:// or https://."),
				_("Invalid setting"), wx.OK | wx.ICON_ERROR, self)
			return False
		for label, ctrl in ((_("output"), self.outputFolderCtrl), (_("download"), self.downloadFolderCtrl)):
			val = ctrl.GetValue().strip()
			if val and not os.path.isdir(val):
				gui.messageBox(
					_("The {which} folder does not exist:\n{path}").format(which=label, path=val),
					_("Invalid setting"), wx.OK | wx.ICON_ERROR, self)
				return False
		return True

	def onSave(self):
		conf = config.conf()
		config.setApiKey(self.apiKeyCtrl.GetValue())
		conf["baseUrl"] = self.baseUrlCtrl.GetValue().strip() or constants.DEFAULT_BASE_URL
		conf["ttsModel"] = self.ttsModelCtrl._values[self.ttsModelCtrl.GetSelection()]
		conf["defaultLanguage"] = self._langCodes[self.langCtrl.GetSelection()]
		conf["pace"] = self._percent_to_fraction(self.paceCtrl)
		conf["ttsTemperature"] = self._percent_to_fraction(self.temperatureCtrl)
		conf["sampleRate"] = int(self.sampleRateCtrl._values[self.sampleRateCtrl.GetSelection()])
		conf["autoPlayTts"] = self.autoPlayCtrl.GetValue()
		conf["sttModel"] = self.sttModelCtrl._values[self.sttModelCtrl.GetSelection()]
		conf["sttCodeSwitching"] = self.codeSwitchCtrl.GetValue()
		conf["visionModel"] = self.visionModelCtrl._values[self.visionModelCtrl.GetSelection()]
		conf["workforceMaxTokens"] = int(self.maxTokensCtrl.GetValue())
		conf["agentMaxSteps"] = int(self.agentStepsCtrl.GetValue())
		conf["docEngine"] = self.docEngineCtrl._values[self.docEngineCtrl.GetSelection()]
		conf["translateModel"] = self.translateModelCtrl._values[self.translateModelCtrl.GetSelection()]
		conf["translateSourceLang"] = self._srcCodes[self.translateSrcCtrl.GetSelection()]
		conf["translateTargetLang"] = self._tgtCodes[self.translateTgtCtrl.GetSelection()]
		conf["translateMode"] = self.translateModeCtrl._values[self.translateModeCtrl.GetSelection()]
		conf["chatModel"] = self.chatModelCtrl._values[self.chatModelCtrl.GetSelection()]
		conf["reasoningEffort"] = models.normalise_effort(conf["chatModel"], conf.get("reasoningEffort"))
		conf["ocrEngine"] = constants.OCR_ENGINE_SARVAM
		conf["ocrLanguage"] = self._ocrLangCodes[self.ocrLangCtrl.GetSelection()]
		conf["ocrOutputFormat"] = self.ocrFormatCtrl._values[self.ocrFormatCtrl.GetSelection()]
		conf["outputFolder"] = self.outputFolderCtrl.GetValue().strip()
		conf["downloadFolder"] = self.downloadFolderCtrl.GetValue().strip()
		conf["streaming"] = self.streamingCtrl.GetValue()
		conf["batchConcurrency"] = self.batchCtrl._values[self.batchCtrl.GetSelection()]
		conf["networkTimeout"] = int(self.timeoutCtrl.GetValue())
		conf["maxRetries"] = int(self.retriesCtrl.GetValue())
		conf["proxyUrl"] = self.proxyCtrl.GetValue().strip()
		conf["debugLogging"] = self.debugCtrl.GetValue()
		conf["checkForUpdates"] = self.updatesCtrl.GetValue()
		logger.setDebug(conf["debugLogging"])
		logger.info("Settings saved.")
