
import re
import json
import subprocess
import tempfile

from pathlib import Path
from google.genai import errors

import chitti_assistant as assistant


# =====================================
# VOICE CONFIGURATION
# =====================================

VOICE = "en-gb+m3"
SPEECH_SPEED = 150
SPEECH_PITCH = 40

voice_enabled = True


# =====================================
# TEXT-TO-SPEECH
# =====================================

def speak(text):

    if not voice_enabled:
        return

    # Remove common Markdown symbols.

    text = re.sub(r"[*#`_]", "", text)

    text = text.strip()

    if not text:
        return

    try:

        # Check that Bluetooth headphones
        # are the default audio output.

        audio = subprocess.check_output(
            [
                "wpctl",
                "inspect",
                "@DEFAULT_AUDIO_SINK@"
            ],
            text=True,
            timeout=5
        )

        if "bluez_output" not in audio:

            print(
                "Voice skipped: Bluetooth "
                "audio output unavailable."
            )

            return

        with tempfile.TemporaryDirectory() as folder:

            audio_file = str(
                Path(folder) / "chitti.wav"
            )

            # Generate speech locally.

            subprocess.run(
                [
                    "espeak-ng",
                    "-v", VOICE,
                    "-s", str(SPEECH_SPEED),
                    "-p", str(SPEECH_PITCH),
                    "-w", audio_file,
                    "--stdin"
                ],
                input=text,
                text=True,
                check=True,
                timeout=30
            )

            # Play through Bluetooth headphones.

            subprocess.run(
                ["pw-play", audio_file],
                check=True,
                timeout=180
            )

    except (
        OSError,
        subprocess.SubprocessError
    ) as error:

        print(
            "Audio error:",
            type(error).__name__
        )


# =====================================
# MAIN CONVERSATIONAL INTERFACE
# =====================================

def main():

    global voice_enabled

    print("=" * 50)
    print("CHITTI - VOICE INTELLIGENCE")
    print("=" * 50)

    print("Vision: Hailo-8 + YOLO11n")
    print("Tracking: ByteTrack")
    print(f"Reasoning: {assistant.MODEL}")
    print("Conversation memory: Enabled")
    print("Voice engine: eSpeak NG")
    print("Audio: Bluetooth headphones")
    print("Motor control: Disabled")

    print("\nCommands:")
    print("/text QUESTION")
    print("/look QUESTION")
    print("/history")
    print("/reset")
    print("/mute")
    print("/voice")
    print("exit")

    print("=" * 50)

    speak(
        "Hello. I am Chitti. "
        "My voice system is online."
    )

    while True:

        try:

            question = input("\nYou: ").strip()

            if not question:
                continue

            if question.lower() in (
                "exit", "quit", "q"
            ):

                speak("Goodbye.")

                break

            if question == "/mute":

                voice_enabled = False

                print("Voice disabled.")

                continue

            if question == "/voice":

                voice_enabled = True

                print("Voice enabled.")

                speak("Voice enabled.")

                continue

            if question == "/history":

                print(
                    json.dumps(
                        list(assistant.history),
                        indent=2
                    )
                )

                continue

            if question == "/reset":

                assistant.history.clear()

                print("Conversation cleared.")

                speak("Conversation cleared.")

                continue

            use_vision = True

            if question.startswith("/text "):

                use_vision = False

                question = question[6:].strip()

            elif question.startswith("/look "):

                question = question[6:].strip()

            if not question:
                continue

            if use_vision:

                print(
                    "\nChitti is analyzing the scene..."
                )

            else:

                print("\nChitti is thinking...")

            answer, elapsed = assistant.ask_chitti(
                question,
                use_vision
            )

            print(f"\nChitti: {answer}")

            print(
                f"\nAI response time: {elapsed:.2f}s"
            )

            print(
                f"Conversation history: "
                f"{len(assistant.history)}/"
                f"{assistant.MAX_HISTORY}"
            )

            # Speak the generated response.

            speak(answer)

        except FileNotFoundError:

            print("Camera observation unavailable.")

        except errors.APIError as error:

            print(
                "Gemini API error:",
                getattr(error, "code", None)
            )

        except (RuntimeError, ValueError, KeyError) as error:

            print("Observation error:", error)

        except (KeyboardInterrupt, EOFError):

            break

        except Exception as error:

            print(
                "Request failed:",
                type(error).__name__
            )

    print("\nChitti stopped.")


if __name__ == "__main__":

    main()
