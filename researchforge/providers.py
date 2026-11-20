"""Live providers are constructed explicitly; no credentials needed for demos."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def make_provider(name):
    if name == "Demo":
        return None
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    prompt = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{user}")])
    if name == "Mistral":
        if not os.getenv("MISTRAL_API_KEY"):
            raise ValueError("Set MISTRAL_API_KEY in your shell before starting the app.")
        from langchain_mistralai import ChatMistralAI
        chain = prompt | ChatMistralAI(model=os.getenv("MISTRAL_MODEL", "mistral-large-latest"), temperature=0, max_tokens=2500, max_retries=2, timeout=60) | StrOutputParser()
        return lambda system, user: chain.invoke({"system": system, "user": user})
    if name == "Sarvam":
        key = os.getenv("SARVAM_API_KEY")
        if not key:
            raise ValueError("Set SARVAM_API_KEY in your shell before starting the app.")
        from langchain_core.runnables import RunnableLambda

        def invoke(value):
            body = {"model": os.getenv("SARVAM_MODEL", "sarvam-105b"),
                    "messages": [{"role": "system" if m.type == "system" else "user", "content": m.content} for m in value.to_messages()],
                    "max_tokens": 2500}
            request = Request("https://api.sarvam.ai/v1/chat/completions", data=json.dumps(body).encode(),
                              headers={"api-subscription-key": key, "Content-Type": "application/json"})
            try:
                with urlopen(request, timeout=90) as response:
                    return json.loads(response.read())["choices"][0]["message"]["content"]
            except (HTTPError, URLError, KeyError) as exc:
                raise RuntimeError("Sarvam request failed. Check credentials, quota and connectivity.") from exc

        chain = prompt | RunnableLambda(invoke)
        return lambda system, user: chain.invoke({"system": system, "user": user})
    raise ValueError("Unknown provider.")
