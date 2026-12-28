# -*- coding: UTF-8 -*-
# Build variables for the Sarvam AI assistant NVDA add-on.
# Consumed by build.py (and compatible with the community add-on template).

addon_info = {
	# Add-on internal module name (must match the globalPlugins package folder).
	"addon_name": "sarvamAI",
	# Human readable summary shown in NVDA's Add-on Store / manager.
	"addon_summary": "Sarvam AI assistant",
	# Longer description.
	"addon_description": (
		"Accessible NVDA add-on for the Sarvam AI platform, built for blind and "
		"visually-impaired users: Bulbul v4 Flash persona voices "
		"chosen by gender, purpose and language; Saaras v4 speech to text with "
		"key terms, speaker separation and word-timed subtitles; Dictate, which "
		"turns speech into clean, ready-to-send text, emails, summaries or meeting "
		"minutes, wherever you are typing; voice cloning in 12 languages; translation of text and of "
		"whole PDF, Word, Excel and PowerPoint files in their own format; Sarvam "
		"Document AI OCR and data extraction to Excel or CSV in 23 languages; "
		"the AI Workforce and a tool-using Sarvam Agent; dubbing of video and "
		"audio into 12 Indian languages with voice cloning; AI vision to describe "
		"images and the screen (NVDA+Alt+A); and model switching between Sarvam 105B and "
		"Sarvam's open models (GLM 5.3, Gemma 4, DeepSeek V4.1 Flash, Qwen 3.8 and more). "
		"Upload almost any file and download results as Word, Markdown, HTML, "
		"RTF, Excel, CSV, JSON, text or audio. Fully keyboard accessible."
	),
	"addon_version": "2.2",
	# Shown as "What's new" in the Add-on Store. The store last had 1.0.7, so
	# this also covers 2.0 and 2.1. Plain text, no double quotes.
	"addon_changelog": (
		"New in 2.2: Dictate turns speech into clean, ready-to-send text in any edit "
		"field; My voices clones a voice, with permission, and speaks 12 languages; 39 "
		"new Bulbul v4 Flash voices, including the first for Odia and Malayalam; "
		"word-timed subtitles; DeepSeek V4.1 Flash 1214 and Qwen 3.8; fixes for "
		"translating documents to and from Odia. "
		"New in 2.1: dubbing of video and audio into 12 languages; NVDA+Alt+A "
		"describes the current window. "
		"New in 2.0: Bulbul v4 Flash voices, Saaras v4 speech recognition, model "
		"switching, the Sarvam Agent, AI vision, Sarvam Document AI, whole-document "
		"translation, data extraction to Excel, and downloads in many formats."
	),
	"addon_author": "Sarvam AI assistant contributors <rakesh.honistyboy@gmail.com>",
	"addon_url": "https://github.com/rakeshhonisty/Sarvam-AI-assistant",
	"addon_sourceURL": "https://github.com/rakeshhonisty/Sarvam-AI-assistant",
	"addon_docFileName": "readme.html",
	"addon_minimumNVDAVersion": "2021.1",
	# For the stable channel this must be a version that is listed, and not marked
	# experimental, in transform/nvdaAPIVersions.json of nvaccess/addon-datastore.
	# (The old nvaccess/addon-datastore-transform repository is out of date.)
	"addon_lastTestedNVDAVersion": "2026.3.3",
	"addon_updateChannel": None,
	"addon_license": "GPL v2",
	"addon_licenseURL": "https://www.gnu.org/licenses/old-licenses/gpl-2.0.html",
}

# Files/directories, relative to the addon/ folder, that make up the package.
addon_package_dirs = ["globalPlugins", "doc", "locale"]

# Python source that should be scanned when generating the translation template.
i18nSources = ["addon/globalPlugins"]
