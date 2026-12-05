import threading

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


class SpeechService:
    def __init__(self):
        self._engine_lock = threading.Lock()

    def speak(self, text):
        if not pyttsx3 or not text or not text.strip():
            return
        threading.Thread(target=self._speak, args=(text,), daemon=True).start()

    def _speak(self, text):
        with self._engine_lock:
            pythoncom = None
            try:
                import pythoncom
                pythoncom.CoInitialize()
                engine = pyttsx3.init()
                engine.say(text)
                engine.runAndWait()
            except Exception:
                pass
            finally:
                if pythoncom is not None:
                    try:
                        pythoncom.CoUninitialize()
                    except Exception:
                        pass


_default_speech = SpeechService()


def speak(text):
    _default_speech.speak(text)
