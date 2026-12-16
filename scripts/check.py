import sys
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT / "minutes"))
import llm
import reports








def main():
    member = {"name": "Ada"}
    sentences = [
        {"n": 0, "text": "I finished the meeting list page."},
        {"n": 1, "text": "I am working on the empty state."},
        {"n": 2, "text": "I am waiting for the API response."},
    ]
    print("Sending a real request to Groq...")
    result = llm.summarize(member, sentences)
    result = reports.validate_update(result, sentences)
    print("Groq request successful.")
    print("Validated result:")
    print(result)

    for section in ("did", "doing", "blockers"):
        for item in result[section]:
            assert item["evidence"]
            assert all(
                number in {0, 1, 2}
                for number in item["evidence"]
            )
    print("Evidence validation passed.")



if __name__ == "__main__":
    main()