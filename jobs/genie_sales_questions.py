"""Twice-daily Genie questions against the "Lakeside Sales Analytics" space (Lakeside Outfitters demo).

Runs as the lakeside-sales-analyst service principal (job run_as). Uses WorkspaceClient() with the job's
runtime identity; this script never reads or mints tokens. Each run asks 3 questions from a rotating list of 5
and logs question, status and a short answer excerpt to lakeside_ops.genie_question_log.
"""
import argparse
import datetime as dt

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.dashboards import MessageStatus
from pyspark.sql import SparkSession

QUESTIONS = [
    "Which customer tier generated the most net revenue in the last 30 days?",
    "What is the discount rate by tier?",
    "What is the average order value by tier and channel?",
    "How much revenue is booked to customers with an Unknown tier?",
    "Which region has the highest net revenue in the last 90 days?",
]
LOG_TABLE = "jwar_sandbox_west_catalog.lakeside_ops.genie_question_log"


def pick_questions(now: dt.datetime) -> list[str]:
    """Three consecutive questions from the rotating list; the start moves on every run (twice a day)."""
    slot = now.timetuple().tm_yday * 2 + (0 if now.hour < 12 else 1)
    return [QUESTIONS[(slot + i) % len(QUESTIONS)] for i in range(3)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--space-id", required=True)
    args = parser.parse_args()

    w = WorkspaceClient()
    asked_by = w.current_user.me().user_name
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)

    rows = []
    for question in pick_questions(now):
        status, conv_id, msg_id, answer, error = "CLIENT_ERROR", None, None, None, None
        try:
            msg = w.genie.start_conversation_and_wait(space_id=args.space_id, content=question)
            status = msg.status.value if msg.status else "UNKNOWN"
            conv_id, msg_id = msg.conversation_id, msg.message_id
            texts = [a.text.content for a in (msg.attachments or []) if a.text and a.text.content]
            answer = (" ".join(texts))[:500] or None
            if msg.error:
                error = str(msg.error.error)[:2000]
        except Exception as exc:  # log and keep going so one bad question does not hide the others
            error = str(exc)[:2000]
        print(f"[{status}] {question}")
        rows.append((now, args.space_id, question, status, conv_id, msg_id, answer, error, asked_by))

    spark = SparkSession.builder.getOrCreate()
    spark.createDataFrame(rows, schema=(
        "asked_at timestamp, space_id string, question string, status string, conversation_id string, "
        "message_id string, answer_excerpt string, error string, asked_by string")) \
        .write.mode("append").insertInto(LOG_TABLE)

    failed = [r for r in rows if r[3] != MessageStatus.COMPLETED.value]
    print(f"logged {len(rows)} questions, {len(failed)} not COMPLETED")
    if failed:
        raise SystemExit(f"{len(failed)} Genie question(s) did not complete; see {LOG_TABLE}")


if __name__ == "__main__":
    main()
