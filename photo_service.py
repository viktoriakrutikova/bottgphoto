import random
import httpx
import config

HEADERS = {"User-Agent": "Mozilla/5.0"}

STOP_WORDS = {
    "найди", "найти", "покажи", "показать", "дай", "хочу", "мне", "пожалуйста",
    "фото", "фотку", "фотки", "фотографию", "фотографии", "картинку", "картинки",
    "картинка", "изображение", "много", "про", "на", "с", "и", "в",
    "find", "show", "photo", "picture", "me", "a", "the", "of",
}


class PhotoError(Exception):
    pass


def _client(extra_headers=None):
    headers = dict(HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    return httpx.AsyncClient(
        timeout=30,
        follow_redirects=True,
        proxy=config.PROXY,
        verify=config.VERIFY_SSL,
        headers=headers,
    )


async def download(url):
    try:
        async with _client({"Referer": "https://pixabay.com/"}) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    except httpx.HTTPError as e:
        raise PhotoError(str(e))


async def get_random_photo(width, height):
    url = f"https://picsum.photos/{width}/{height}?random={random.randint(1, 10**6)}"
    return await download(url)


def _clean_words(text):
    words = text.lower().replace(",", " ").split()
    cleaned = [w for w in words if w not in STOP_WORDS]
    return cleaned or words


def _is_russian(text):
    for ch in text.lower():
        if "а" <= ch <= "я" or ch == "ё":
            return True
    return False


async def _translate_mymemory(client, text):
    params = {"q": text, "langpair": "ru|en"}
    response = await client.get(
        "https://api.mymemory.translated.net/get", params=params
    )
    response.raise_for_status()
    result = response.json()["responseData"]["translatedText"]
    if not result or "MYMEMORY" in result.upper():
        raise ValueError("MyMemory не вернул перевод")
    return result.strip().lower()


async def _translate_google(client, text):
    params = {"client": "gtx", "sl": "ru", "tl": "en", "dt": "t", "q": text}
    response = await client.get(
        "https://translate.googleapis.com/translate_a/single", params=params
    )
    response.raise_for_status()
    data = response.json()
    return "".join(part[0] for part in data[0] if part[0]).strip()


async def _translate(client, text):
    try:
        return await _translate_mymemory(client, text)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        print("MyMemory не сработал:", e)
    return await _translate_google(client, text)

async def _search(client, query, lang):
    params = {
        "key": config.PIXABAY_KEY,
        "q": query,
        "image_type": "photo",
        "per_page": 20,
        "lang": lang,
    }
    response = await client.get("https://pixabay.com/api/", params=params)
    response.raise_for_status()
    return response.json().get("hits", [])


async def search_photo_url(keyword):
    words = _clean_words(keyword)
    phrase = " ".join(words)
    russian = _is_russian(phrase)

    try:
        async with _client() as client:
            queries = []

            if russian:
                try:
                    translated = await _translate(client, phrase)
                    if translated:
                        print(f"Перевод: '{phrase}' -> '{translated}'")
                        queries.append((translated, "en"))
                except (httpx.HTTPError, ValueError, IndexError, TypeError) as e:
                    print("Перевод не удался:", e)
                queries.append((phrase, "ru"))
                queries += [(w, "ru") for w in words]
            else:
                queries.append((phrase, "en"))
                queries += [(w, "en") for w in words]

            seen = set()
            for q, lang in queries:
                if (q, lang) in seen:
                    continue
                seen.add((q, lang))
                print(f"Ищу: '{q}' (язык: {lang})")
                hits = await _search(client, q, lang)
                if hits:
                    return random.choice(hits[:5])["webformatURL"]
    except (httpx.HTTPError, ValueError) as e:
        raise PhotoError(str(e))

    raise PhotoError("ничего не найдено")