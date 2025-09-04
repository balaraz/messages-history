import inspect
from functools import wraps
from collections import deque
from collections.abc import Callable
from typing import Any, Final, ParamSpec, TypeVar

import ui
import api
import tones
import addonHandler
import globalPluginHandler
from scriptHandler import script, getLastScriptRepeatCount
from logHandler import log
from inputCore import InputGesture


addonHandler.initTranslation()


P = ParamSpec("P")
R = TypeVar("R")
Entry = dict[str, Any]



class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	scriptCategory: Final = _("Messages History")

	def __init__(self):
		super().__init__()

		self._history: deque[Entry] = deque(maxlen=100)
		self._origin_message: Final = ui.message

		log.info("Decorate ui.message")
		ui.message = self._catch_messages(ui.message)
	
	def _catch_messages(self, func: Callable[P, R]) -> Callable[P, R]:
		func_sig = inspect.signature(func)
		
		@wraps(func)
		def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
			res = func(*args, **kwargs)
			entry = func_sig.bind_partial(*args, **kwargs).arguments
			self._history.append(entry)
			return res
		
		decorator_warning = "\n\nDecorated by messagesHistory addon"
		if wrapper.__doc__:
			wrapper.__doc__ += decorator_warning
		else:
			wrapper.__doc__ = decorator_warning
		
		return wrapper

	@script(
			# Translators: Description of the gesture
		description=_("Reports the last message and copies it to the clipboard when repeated."),
		gesture="KB:NVDA+shift+tab"
	)
	def script_lastMessage(self, gesture: InputGesture):
		e: Entry = self._history[-1] if self._history else {"text": _("No saved messages")}
		if getLastScriptRepeatCount() == 0:
			self._origin_message(**e)
		elif api.copyToClip(e["text"]):
			tones.beep(300, 100)
		else:
			ui.message(_("Failed to copy to clipboard."))
