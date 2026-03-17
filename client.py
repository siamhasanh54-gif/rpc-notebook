import xmlrpc.client
from datetime import datetime

URL = "http://127.0.0.1:8000"

def safe_call(fn, *args):
    try:
        return fn(*args)
    except Exception as e:
        return {"status": "error", "message": f"RPC failure: {e}"}

def main():
    p = xmlrpc.client.ServerProxy(URL, allow_none=True)

    while True:
        print("\n1 Add note | 2 Get topic | 3 List topics | 4 Wiki search | 5 Append wiki to topic | 0 Exit")
        c = input("Choose: ").strip()

        if c == "1":
            topic = input("Topic: ").strip()
            text = input("Text: ").strip()
            ts = datetime.now().isoformat(timespec="seconds")
            print(safe_call(p.add_note, topic, text, ts))

        elif c == "2":
            topic = input("Topic: ").strip()
            print(safe_call(p.get_topic, topic))

        elif c == "3":
            print(safe_call(p.list_topics))

        elif c == "4":
            term = input("Wiki term: ").strip()
            print(safe_call(p.wiki_search, term, 3))

        elif c == "5":
            topic = input("Topic to append into: ").strip()
            term = input("Wiki term: ").strip()
            print(safe_call(p.append_wiki_to_topic, topic, term, 3))

        elif c == "0":
            break

if __name__ == "__main__":
    main()
