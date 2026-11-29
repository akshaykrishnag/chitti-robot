import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from google.genai import errors
import chitti_assistant as assistant

HOME = Path.home()
PIPER_PYTHON = HOME / 'chitti_tts/.venv/bin/python'
VOICE_DIR = HOME / 'chitti_tts/voices'
VOICES = {
    'alan': ('en_GB-alan-medium', 'English'),
    'rohan': ('hi_IN-rohan-medium', 'Hindi'),
    'pratham': ('hi_IN-pratham-medium', 'Hindi'),
    'espeak': (None, 'English'),
}
BASE_PROMPT = assistant.SYSTEM_PROMPT
voice = 'alan'
muted = False


# Local routing: ambiguous requests default to text for privacy.
# Explicit /look and /text always override these rules.
TEXT_PATTERNS = (
    r"\b(?:previous|earlier|last|first) (?:question|message|answer|conversation|observation|response)\b",
    r"\b(?:remember|recall|what did (?:i|you) (?:say|ask|see|mention)|what was my)\b",
    r"\b(?:yaad|pichl[aei]|pehle (?:kya|maine|tumne))\b",
)
VISION_PATTERNS = (
    r"\b(?:what|who|which|how many)\b.{0,60}\b(?:see|visible|in (?:front of|the room|the image|the camera|the scene)|around you|surroundings)\b",
    r"\b(?:can you see|do you see|look at|look around|describe (?:the |your |my )?(?:room|scene|surroundings|view|desk))\b",
    r"\b(?:what|which)\b.{0,60}\b(?:am i holding|in my hand|am i wearing|is on (?:my|the) (?:desk|table)|is nearest|is closest)\b",
    r"\b(?:what|which) colou?r\b.{0,60}\b(?:my|this|that|the)\b",
    r"\bwhere (?:is|are)\b.{0,60}\b(?:my|this|that|the (?:person|laptop|phone|object|cup|bottle|chair|board))\b",
    r"\b(?:is|are) there\b.{0,60}\b(?:person|people|obstacle|object|chair|table|laptop|phone)\b",
    r"\b(?:dikh\w*|dekh\w*|(?:mere|mera|meri) (?:haath|hath|shirt)|(?:tumhare|mere) saamne|(?:tumhare|mere) samne|(?:aaspaas|aas paas)|(?:kahan|kidhar) (?:hai|hain))\b",
)
HINDI_TEXT = ('याद', 'पहला सवाल', 'पिछला सवाल', 'पहले क्या', 'मैंने क्या पूछा', 'मैंने क्या कहा')
HINDI_VISION = ('दिख', 'देख', 'सामने', 'आसपास', 'आस-पास', 'मेरे हाथ', 'मेरी शर्ट', 'कौन सा रंग', 'कहाँ है', 'कहां है', 'किधर है')


def choose_vision(question):
    q = ' '.join(question.casefold().split())
    if any(term in q for term in HINDI_TEXT) or any(re.search(p, q) for p in TEXT_PATTERNS):
        return False
    return any(term in q for term in HINDI_VISION) or any(re.search(p, q) for p in VISION_PATTERNS)


def available(name):
    model, _ = VOICES[name]
    if model is None:
        return True
    return (PIPER_PYTHON.is_file()
            and (VOICE_DIR / (model + '.onnx')).is_file()
            and (VOICE_DIR / (model + '.onnx.json')).is_file())


def show_voices():
    for name, (model, language) in VOICES.items():
        print(f'{name}: {language} | '
              f'{"ready" if available(name) else "not downloaded"}'
              f'{" (selected)" if name == voice else ""}')
    print('Speech:', 'muted' if muted else 'on')


def speak(text):
    if muted:
        return
    text = re.sub(r'[*#`_]', '', text).strip()
    if not text:
        return
    # Only play when the selected default is our Rockerz 558.
    try:
        audio = subprocess.check_output(
            ['wpctl', 'inspect', '@DEFAULT_AUDIO_SINK@'],
            text=True, timeout=5)
        match = re.search(r'node\.name\s*=\s*"([^"]+)"', audio)
        target = match.group(1) if match else ''
        if not (target.startswith('bluez_output.') and
                '04_57_91_A4_F5_16' in target.upper()):
            print('Voice skipped: select Rockerz 558 as default output.')
            return
        model, language = VOICES[voice]
        with tempfile.TemporaryDirectory() as folder:
            wav = str(Path(folder) / 'chitti.wav')
            env = os.environ.copy()
            env.pop('PYTHONPATH', None)
            env.pop('GEMINI_API_KEY', None)
            env.pop('GOOGLE_API_KEY', None)
            if model:
                try:
                    subprocess.run(
                        [str(PIPER_PYTHON), '-m', 'piper', '-m',
                         str(VOICE_DIR / (model + '.onnx')), '-f', wav,
                         '--', text], env=env, check=True, timeout=90)
                except (OSError, subprocess.SubprocessError):
                    print('Piper failed; using eSpeak for this response.')
                    model = None
            if not model:
                subprocess.run(
                    ['espeak-ng', '-v',
                     'hi' if language == 'Hindi' else 'en-gb+m3',
                     '-s', '150', '-w', wav, '--stdin'],
                    input=text, text=True, check=True, timeout=30)
            subprocess.run(['pw-play', '--target', target, wav],
                           check=True, timeout=180)
    except (OSError, subprocess.SubprocessError) as error:
        print('Audio error:', type(error).__name__)


def sample():
    if VOICES[voice][1] == 'Hindi':
        return 'नमस्ते, मैं चिट्टी हूँ। मेरी आवाज़ अब काम कर रही है।'
    return 'Hello, I am Chitti. My voice system is online.'


def main():
    global voice, muted
    if not available(voice):
        voice = 'espeak'
    print('CHITTI - MULTILINGUAL SMART ASSISTANT')
    print('Motor control disabled. Auto vision/text routing enabled.')
    print('Ambiguous questions use text. /look forces camera; /text forces text.')
    print('/voice alan | /voice rohan | /voice pratham | /voice espeak')
    print('/voices /test /mute /voice /text /look /history /reset exit')
    show_voices()
    speak(sample())
    while True:
        try:
            question = input('\nYou: ').strip()
            command = question.lower()
            if not question:
                continue
            if command in ('exit', 'quit', 'q'):
                break
            if command == '/voices':
                show_voices()
                continue
            if command == '/mute':
                muted = True
                print('Speech muted.')
                continue
            if command == '/voice':
                muted = False
                print('Speech enabled.')
                continue
            if command.startswith('/voice '):
                name = command.split(maxsplit=1)[1].strip()
                if name not in VOICES or not available(name):
                    print('Voice unknown or not installed. Use /voices.')
                    continue
                voice = name
                muted = False
                print('Selected:', voice, '|', VOICES[voice][1])
                speak(sample())
                continue
            if command == '/test':
                if muted:
                    print('Speech is muted. Type /voice first.')
                else:
                    speak(sample())
                continue
            if command == '/history':
                print(json.dumps(list(assistant.history),
                                 ensure_ascii=False, indent=2))
                continue
            if command == '/reset':
                assistant.history.clear()
                print('Conversation cleared.')
                continue
            use_vision = choose_vision(question)
            if command.startswith('/text '):
                use_vision = False
                question = question[6:].strip()
            elif command.startswith('/look '):
                use_vision = True
                question = question[6:].strip()
            elif command.startswith('/'):
                print('Unknown command. Use /voices or see startup help.')
                continue
            if not question:
                continue
            language = VOICES[voice][1]
            instruction = ('Respond in natural Hindi using Devanagari script. '
                           'Write technical terms phonetically in Hindi when '
                           'practical.' if language == 'Hindi' else
                           'Respond in natural English.')
            assistant.SYSTEM_PROMPT = BASE_PROMPT + '\n' + instruction + (
                '\nKeep responses concise and easy to speak aloud. '
                'Do not treat visual distance estimates as measurements.')
            print('Mode:', 'VISION (one snapshot sent to Gemini)' if use_vision else 'TEXT (no new image sent)')
            answer, elapsed = assistant.ask_chitti(question, use_vision)
            print(f'\nChitti: {answer}')
            print(f'AI response time: {elapsed:.2f}s')
            speak(answer)
        except (KeyboardInterrupt, EOFError):
            break
        except errors.APIError as error:
            print('Gemini API error:', getattr(error, 'code', None))
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            print('Observation/audio error:', error)
    print('Chitti stopped.')


if __name__ == '__main__':
    main()
