# Policy FAQ Bot

Answers employees' questions from the Riverbend Software employee handbook, with the page of every source. It refuses questions that the handbook doesn't cover, and logs them to `unanswered.csv` for HR.

![The Policy FAQ Bot answering a question](screenshot.png)

## Run it

Install [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com), then pull the two models:

```
ollama pull granite4.1:3b
ollama pull embeddinggemma-2:270m
```

Copy `.env.example` to `.env`, and start the bot:

```
uv run streamlit run app.py
```

Click **Rebuild index** once, then ask a question.

Riverbend Software and its handbook are made up for this project.
