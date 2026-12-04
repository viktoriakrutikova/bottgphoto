from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from telegram.request import HTTPXRequest

import config
import handlers


def make_request():
    return HTTPXRequest(
        proxy=config.PROXY,
        connect_timeout=30,
        read_timeout=30,
        write_timeout=30,
        pool_timeout=30,
        httpx_kwargs={"verify": config.VERIFY_SSL},
    )


def main():
    app = (
        ApplicationBuilder()
        .token(config.TOKEN)
        .request(make_request())
        .get_updates_request(make_request())
        .build()
    )

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("history", handlers.history_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.text_message))
    app.add_error_handler(handlers.error_handler)

    print("Бот запущен")
    app.run_polling()


if __name__ == "__main__":
    main()