
import json
import time

from collections import deque
from google.genai import types, errors

import gemini_assistant as vision


# =====================================
# CONFIGURATION
# =====================================

MODEL = vision.MODEL

client = vision.client

MAX_HISTORY = 6

history = deque(maxlen=MAX_HISTORY)


# =====================================
# SYSTEM INSTRUCTIONS
# =====================================

SYSTEM_PROMPT = vision.SYSTEM_PROMPT + """

You now have short-term conversational context.

Use previous questions and answers to
understand follow-up questions.

Previous observations may be outdated
because the environment can change.

When a fresh image is provided, prioritize
that image over previous observations.

When no image is provided, do not claim
to see the current environment.

Distinguish between remembered information
and current visual observations.

Previous answers may contain mistakes.
Do not assume that they are ground truth.

Do not estimate exact physical distances
using bounding boxes or image size.

You have no permission to control motors.

Never claim to have performed an action
that you have not actually performed.
"""


# =====================================
# CONVERSATIONAL REASONING
# =====================================

def ask_chitti(question, use_vision=True):

    prompt_data = {

        "conversation_history": list(history),

        "current_question": question,

        "fresh_image_available": use_vision

    }

    contents = []

    if use_vision:

        scene, image = vision.get_observation()

        prompt_data["current_scene"] = scene

        image_part = types.Part.from_bytes(
            data=image,
            mime_type="image/jpeg"
        )

        contents.append(image_part)

    contents.append(
        json.dumps(prompt_data, indent=2)
    )

    start = time.perf_counter()

    response = client.models.generate_content(

        model=MODEL,

        contents=contents,

        config=types.GenerateContentConfig(

            system_instruction=SYSTEM_PROMPT,

            temperature=0.3,

            max_output_tokens=1024

        )

    )

    elapsed = time.perf_counter() - start

    answer = response.text

    if not answer:

        return "I could not generate a response.", elapsed

    history.append({

        "question": question,

        "answer": answer,

        "used_camera": use_vision,

        "timestamp": time.time()

    })

    return answer, elapsed


# =====================================
# TERMINAL INTERFACE
# =====================================

def main():

    print("=" * 50)
    print("CHITTI - CONVERSATIONAL INTELLIGENCE")
    print("=" * 50)

    print("Vision: Hailo-8 + YOLO11n")
    print("Tracking: ByteTrack")
    print(f"LLM: {MODEL}")
    print("Conversation memory: Enabled")
    print(f"History: {MAX_HISTORY} recent exchanges")
    print("Motor control: Disabled")

    print("\nAvailable commands:")

    print("/text QUESTION - Text-only question")
    print("/look QUESTION - Visual question")
    print("/history - Show conversation history")
    print("/reset - Clear conversation history")
    print("exit - Stop Chitti")

    print("\nNormal questions use the camera.")

    print("=" * 50)

    while True:

        try:

            question = input("\nYou: ").strip()

            if not question:
                continue

            if question.lower() in (
                "exit", "quit", "q"
            ):
                break

            if question == "/reset":

                history.clear()

                print("Chitti: Conversation cleared.")

                continue

            if question == "/history":

                print(
                    json.dumps(
                        list(history),
                        indent=2
                    )
                )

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

                print(
                    "\nChitti is thinking..."
                )

            answer, elapsed = ask_chitti(
                question,
                use_vision
            )

            print(f"\nChitti: {answer}")

            print(
                f"\nResponse time: {elapsed:.2f}s"
            )

            print(
                f"Conversation history: "
                f"{len(history)}/{MAX_HISTORY}"
            )

        except FileNotFoundError:

            print(
                "Camera unavailable. "
                "Check hailo_perception.py."
            )

        except errors.APIError as error:

            code = getattr(error, "code", None)

            if code == 429:

                print(
                    "Gemini rate limit or quota reached."
                )

            else:

                print(f"Gemini API error: {code}")

        except (
            RuntimeError,
            ValueError,
            KeyError
        ) as error:

            print(f"Observation error: {error}")

        except (KeyboardInterrupt, EOFError):

            break

        except Exception as error:

            print(
                "Request failed:",
                type(error).__name__
            )

    print("\nChitti assistant stopped.")


if __name__ == "__main__":

    main()
