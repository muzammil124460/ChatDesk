import re
import base64
from email.mime.text import MIMEText
from html.parser import HTMLParser

from googleapiclient.discovery import build
from langchain_core.tools import tool
from ai.interrupts.inter import interrupts
from types import SimpleNamespace


# =====================================
# Token control settings
# =====================================

MAX_BODY_CHARS = 3000          # single email body sent to the LLM
MAX_THREAD_BODY_CHARS = 1500   # per message inside a thread
MAX_THREAD_MESSAGES = 10       # messages returned from a thread
MAX_LIST = 10                  # emails returned by list/search


class _TextExtractor(HTMLParser):
    """Converts HTML to plain text using only the standard library."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip += 1
        elif tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(html):
    try:
        parser = _TextExtractor()
        parser.feed(html)
        return "".join(parser.parts)
    except Exception:
        return re.sub(r"<[^>]+>", " ", html)


def clean_text(text, limit):
    # Long tracking links waste a lot of tokens
    text = re.sub(r"https?://\S{60,}", "[link]", text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()

    if len(text) > limit:
        return (
            text[:limit]
            + f"\n[BODY TRUNCATED, total {len(text)} chars. "
            "Do not call this tool again; answer from the text above.]"
        )

    return text


def create_gmail_tools(credentials):

    # =====================================
    # 1. Create Gmail service only once
    # =====================================

    service = build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )

    # =====================================
    # Helper functions
    # =====================================

    def decode_data(data):
        if not data:
            return ""

        # Gmail uses URL-safe Base64
        data += "=" * (-len(data) % 4)

        decoded = base64.urlsafe_b64decode(data)

        return decoded.decode("utf-8", errors="replace")


    def get_header(headers, name):
        for header in headers:
            if header.get("name", "").lower() == name.lower():
                return header.get("value", "")

        return ""


    def get_parts(payload):
        parts = []

        if payload.get("parts"):
            for part in payload["parts"]:
                parts.extend(get_parts(part))
        else:
            parts.append(payload)

        return parts


    def extract_body(payload, limit=MAX_BODY_CHARS):
        parts = get_parts(payload)

        # Prefer plain text
        for part in parts:
            if part.get("mimeType", "") == "text/plain":
                data = part.get("body", {}).get("data")

                if data:
                    return clean_text(decode_data(data), limit)

        # Fallback to HTML, converted to plain text
        for part in parts:
            if part.get("mimeType", "") == "text/html":
                data = part.get("body", {}).get("data")

                if data:
                    return clean_text(
                        html_to_text(decode_data(data)), limit
                    )

        return ""


    def extract_email_details(message, limit=MAX_BODY_CHARS):

        payload = message.get("payload", {})
        headers = payload.get("headers", [])

        return {
            "id": message.get("id"),
            "thread_id": message.get("threadId"),
            "sender": get_header(headers, "From"),
            "to": get_header(headers, "To"),
            "subject": get_header(headers, "Subject"),
            "date": get_header(headers, "Date"),
            "snippet": message.get("snippet", "")[:200],
            "body": extract_body(payload, limit)
        }


    def summarize_messages(refs):
        """Turn bare message ids into small summaries (no body)."""

        summaries = []

        for ref in refs:
            message = service.users().messages().get(
                userId="me",
                id=ref["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()

            headers = message.get("payload", {}).get("headers", [])

            summaries.append({
                "id": message.get("id"),
                "thread_id": message.get("threadId"),
                "sender": get_header(headers, "From"),
                "subject": get_header(headers, "Subject"),
                "date": get_header(headers, "Date"),
                "snippet": message.get("snippet", "")[:150]
            })

        return summaries


    def create_raw_message(to, subject, body, cc="", bcc=""):

        email_message = MIMEText(body, "plain", "utf-8")

        email_message["To"] = to
        email_message["Subject"] = subject

        if cc:
            email_message["Cc"] = cc

        if bcc:
            email_message["Bcc"] = bcc

        raw = base64.urlsafe_b64encode(
            email_message.as_bytes()
        ).decode("utf-8")

        return raw


    # =====================================
    # A. READING TOOLS
    # =====================================

    # 1. Search emails

    @tool
    def search_emails(query: str):
        """
        Search Gmail using queries like:
        from:google, is:unread, subject:meeting.
        Returns sender, subject, date and snippet for each email.
        """

        result = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=MAX_LIST
        ).execute()

        return {
            "emails": summarize_messages(result.get("messages", [])),
            "next_page_token": result.get("nextPageToken")
        }


    # 2. List recent emails

    @tool
    def list_emails(max_results: int = 5):
        """
        Get recent inbox emails (newest first).
        Returns sender, subject, date and snippet for each email.
        """

        max_results = max(1, min(max_results, MAX_LIST))

        result = service.users().messages().list(
            userId="me",
            labelIds=["INBOX"],
            maxResults=max_results
        ).execute()

        return summarize_messages(result.get("messages", []))


    # 3. Read email

    @tool
    def read_email(email_id: str):
        """
        Read an email using its Gmail message ID.
        Long bodies are shortened.
        """

        message = service.users().messages().get(
            userId="me",
            id=email_id,
            format="full"
        ).execute()

        return extract_email_details(message)


    # 4. Get complete email conversation

    @tool
    def get_email_thread(thread_id: str):
        """
        Get messages from an email conversation (latest 10, shortened).
        """

        thread = service.users().threads().get(
            userId="me",
            id=thread_id,
            format="full"
        ).execute()

        all_messages = thread.get("messages", [])
        messages = [
            extract_email_details(m, MAX_THREAD_BODY_CHARS)
            for m in all_messages[-MAX_THREAD_MESSAGES:]
        ]

        return messages


    # 5. Get email attachments (metadata only)

    @tool
    def get_attachments(email_id: str):
        """
        List attachment names, types and sizes of an email.
        File content is not returned.
        """

        message = service.users().messages().get(
            userId="me",
            id=email_id,
            format="full"
        ).execute()

        payload = message.get("payload", {})
        attachments = []

        for part in get_parts(payload):

            filename = part.get("filename")

            if not filename:
                continue

            body = part.get("body", {})

            if not body.get("attachmentId"):
                continue

            attachments.append({
                "filename": filename,
                "mime_type": part.get("mimeType"),
                "size": body.get("size", 0),
                "attachment_id": body.get("attachmentId")
            })

        return attachments


    # =====================================
    # B. EMAIL MANAGEMENT TOOLS
    # =====================================

    # 6. Mark email as read

    @tool
    def mark_as_read(email_id: str):
        """
        Mark an email as read.
        """

        result = service.users().messages().modify(
            userId="me",
            id=email_id,
            body={
                "removeLabelIds": ["UNREAD"]
            }
        ).execute()

        return {"status": "marked_as_read", "id": result.get("id")}


    # 7. Mark email as unread

    @tool
    def mark_as_unread(email_id: str):
        """
        Mark an email as unread.
        """

        result = service.users().messages().modify(
            userId="me",
            id=email_id,
            body={
                "addLabelIds": ["UNREAD"]
            }
        ).execute()

        return {"status": "marked_as_unread", "id": result.get("id")}


    # 8. Archive email

    @tool
    def archive_email(email_id: str):
        """
        Remove an email from the inbox without deleting it.
        """

        result = service.users().messages().modify(
            userId="me",
            id=email_id,
            body={
                "removeLabelIds": ["INBOX"]
            }
        ).execute()

        return {"status": "archived", "id": result.get("id")}


    # 9. Move email to trash

    @tool
    def trash_email(email_id: str,body:dict):
        """
        Move an email to Gmail trash.
        """
        print("TRASH TOOL CALLED")


        res = interrupts(
            "trash_email",
            {"data":body},
            "do you wanna trash this email really "
        )



        if res["status"] == "approved":

            result = service.users().messages().trash(
                userId="me",
                id=email_id
            ).execute()

            return {"status": "moved_to_trash", "id": result.get("id")}

        elif res["status"] == "rejected":

            return {
                "status": "user_rejection",
                "message": "user cancelled to trash email"
            }

        elif res["status"] == "edit":

            return {
                "status": "edit_request",
                "email_id": email_id,
                "feedback": res["feedback"]
            }

        return {
            "status": "unknown_response",
            "message": f"Unexpected status: {res["status"]}"
        }


    # 10. Manage labels

    @tool
    def manage_labels(
        action: str,
        email_id: str = "",
        label_id: str = "",
        label_name: str = ""
    ):
        """
        Manage Gmail labels.

        Actions:
        list, create, apply, remove.
        """

        if action == "list":

            result = service.users().labels().list(
                userId="me"
            ).execute()

            return [
                {"id": l.get("id"), "name": l.get("name")}
                for l in result.get("labels", [])
            ]


        elif action == "create":

            if not label_name:
                return {"error": "label_name is required"}

            result = service.users().labels().create(
                userId="me",
                body={"name": label_name}
            ).execute()

            return {"id": result.get("id"), "name": result.get("name")}


        elif action == "apply":

            if not email_id or not label_id:
                return {"error": "email_id and label_id are required"}

            result = service.users().messages().modify(
                userId="me",
                id=email_id,
                body={
                    "addLabelIds": [label_id]
                }
            ).execute()

            return {"status": "label_applied", "id": result.get("id")}


        elif action == "remove":

            if not email_id or not label_id:
                return {"error": "email_id and label_id are required"}

            result = service.users().messages().modify(
                userId="me",
                id=email_id,
                body={
                    "removeLabelIds": [label_id]
                }
            ).execute()

            return {"status": "label_removed", "id": result.get("id")}


        return {
            "error": "Invalid action. Use list, create, apply or remove."
        }


    # =====================================
    # C. EMAIL COMMUNICATION TOOLS
    # =====================================

    # 11. Send new email

    @tool
    def send_email(
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = ""
    ):
        """
        Send a new email.
        """

        

        raw = create_raw_message(
            to, subject, body, cc, bcc
        )

        res = interrupts(
            "send_email",
            {
             "data":raw
            },
            "do you  really want to send this email "
        )

        if res["status"] == "approved":
            

            result = service.users().messages().send(
                userId="me",
                body={"raw": raw}
            ).execute()

            return {
                "status": "sent",
                "message_id": result.get("id"),
                "thread_id": result.get("threadId")
            }

        elif res["status"] == "rejected":

            return{
                "status":"user_rejection",
                "message":"you just canceled to send email"
            }

        elif res["status"] == "edit":
             return {
                            "status": "edit_request",
                            "email": raw,
                            "feedback": res["feedback"]
                        }
        return {
                    "status": "unknown_response",
                    "message": f"Unexpected status: {res["status"]}"
                }



    # 12. Reply to email

    @tool
    def reply_email(email_id: str, body: str):
        """
        Reply to an existing email.
        """

        original = service.users().messages().get(
            userId="me",
            id=email_id,
            format="full"
        ).execute()

        payload = original.get("payload", {})
        headers = payload.get("headers", [])

        recipient = (
            get_header(headers, "Reply-To")
            or get_header(headers, "From")
        )

        subject = get_header(headers, "Subject")
        message_id = get_header(headers, "Message-ID")
        references = get_header(headers, "References")

        if not recipient or not message_id:
            return {"error": "Original reply information is missing"}

        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}"

        reply = MIMEText(body, "plain", "utf-8")
        reply["To"] = recipient
        reply["Subject"] = subject
        reply["In-Reply-To"] = message_id
        reply["References"] = f"{references} {message_id}".strip()

        raw = base64.urlsafe_b64encode(
            reply.as_bytes()
        ).decode("utf-8")

        result = service.users().messages().send(
            userId="me",
            body={
                "raw": raw,
                "threadId": original.get("threadId")
            }
        ).execute()

        return {
            "status": "reply_sent",
            "message_id": result.get("id"),
            "thread_id": result.get("threadId")
        }


    # 13. Forward email

    @tool
    def forward_email(email_id: str, to: str):
        """
        Forward an email as quoted text.
        Original attachments are not forwarded by this version.
        """

        original = service.users().messages().get(
            userId="me",
            id=email_id,
            format="full"
        ).execute()

        # Forwarding needs the full body, so use a much higher limit here.
        # This runs inside the tool and the text is NOT sent to the LLM.
        details = extract_email_details(original, limit=100000)

        forwarded_body = f"""
---------- Forwarded message ----------

From: {details["sender"]}
Date: {details["date"]}
Subject: {details["subject"]}

{details["body"]}
"""

        subject = details["subject"]

        if not subject.lower().startswith("fwd:"):
            subject = f"Fwd: {subject}"

        raw = create_raw_message(
            to,
            subject,
            forwarded_body
        )

        result = service.users().messages().send(
            userId="me",
            body={"raw": raw}
        ).execute()

        return {
            "status": "forwarded",
            "message_id": result.get("id")
        }


    # 14. Create draft

    @tool
    def create_draft(
        to: str,
        subject: str,
        body: str
    ):
        """
        Create an email draft without sending it.
        """

        raw = create_raw_message(
            to, subject, body
        )

        result = service.users().drafts().create(
            userId="me",
            body={
                "message": {
                    "raw": raw
                }
            }
        ).execute()

        return {
            "status": "draft_created",
            "draft_id": result.get("id")
        }


    # 15. Send saved draft

    @tool
    def send_draft(draft_id: str):
        """
        Send an existing Gmail draft.
        """

        res = interrupts(
            "send_draft",
           {"data",draft_id,},
            "do you wanna send draft message"

        )

        if res["status"] == "approved":

            result = service.users().drafts().send(
                userId="me",
                body={
                    "id": draft_id
                }
            ).execute()

            return {
                "status": "draft_sent",
                "message_id": result.get("id"),
                "thread_id": result.get("threadId")
            }
        elif res["status"] == "rejected":

            return{
                "status":"user_rejection",
                "message":"user rejected this operation "
            }

        elif res["status"] == "edit":

            return {
                                    "status": "edit_request",
                                    "feedback": res["feedback"],
                                    "draft_id":draft_id
                                    }
        return {
                            "status": "unknown_response",
                            "message": f"Unexpected status: {res["status"]}"
                        }


    # =====================================
    # Return all 15 tools
    # =====================================

    return [
        search_emails,
        list_emails,
        read_email,
        get_email_thread,
        get_attachments,
        mark_as_read,
        mark_as_unread,
        archive_email,
        trash_email,
        manage_labels,
        send_email,
        reply_email,
        forward_email,
        create_draft,
        send_draft
    ]