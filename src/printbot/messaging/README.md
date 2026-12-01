# messaging

Telegram front end built on aiogram 3. Never imports `storage`.

## Current implementation

`AllowlistMiddleware` runs at the dispatcher update boundary. It drops updates without an
allowlisted user before any handler runs. The message router acknowledges `/start` with
`Printbot is ready.`. A plain text message is submitted with its chat and Telegram update IDs and
receives `Queued for printing.` once. Duplicate updates receive no second acknowledgement.

A voice message is rejected with a reply when it exceeds the configured duration (`VOICE_MAX_SECONDS`) or 10 MB. Otherwise it is downloaded to `<data_dir>/voice/<update_id>.ogg`, submitted as a voice job, and acknowledged with `Queued for printing.`. A duplicate update reuses the existing file (or removes a file it just downloaded) and receives no
second acknowledgement. A failed download leaves no partial file.

`TelegramNotifier` reports conversion, ready, printing, printed, and failure states. Telegram API
errors are logged without stopping job processing. The package depends on job ports and never
imports storage or concrete printer code.

For fake printing, `job_output` sends the generated PNG as a Telegram document. A successful upload
is reported to the print worker so it can remove the local file. A failed upload does not remove it.

URL, document, image, settings, command, and callback routers remain planned.
