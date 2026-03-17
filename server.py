from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
import xml.etree.ElementTree as ET
from datetime import datetime
import os, threading
import requests

DB_FILE = "notes.xml"
db_lock = threading.Lock()

def init_db():
    if not os.path.exists(DB_FILE):
        root = ET.Element("notebook")
        ET.ElementTree(root).write(DB_FILE, encoding="utf-8", xml_declaration=True)

def load_tree():
    init_db()
    return ET.parse(DB_FILE)

def save_tree(tree):
    tree.write(DB_FILE, encoding="utf-8", xml_declaration=True)

def pretty_indent(elem, level=0):
    i = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = i + "  "
        for child in elem:
            pretty_indent(child, level + 1)
        if not elem.tail or not elem.tail.strip():
            elem.tail = i
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = i

def add_note(topic, text, timestamp=None):
    if not topic or not text:
        return {"status": "error", "message": "Topic and text are required."}
    if not timestamp:
        timestamp = datetime.now().isoformat(timespec="seconds")

    with db_lock:
        tree = load_tree()
        root = tree.getroot()

        topic_node = None
        for t in root.findall("topic"):
            if t.get("name") == topic:
                topic_node = t
                break
        if topic_node is None:
            topic_node = ET.SubElement(root, "topic", attrib={"name": topic})

        note = ET.SubElement(topic_node, "note")
        ET.SubElement(note, "timestamp").text = timestamp
        ET.SubElement(note, "text").text = text

        pretty_indent(root)
        save_tree(tree)

    return {"status": "ok", "message": f"Saved note under '{topic}' at {timestamp}."}

def get_topic(topic):
    if not topic:
        return {"status": "error", "message": "Topic is required."}

    with db_lock:
        tree = load_tree()
        root = tree.getroot()
        for t in root.findall("topic"):
            if t.get("name") == topic:
                notes = []
                for n in t.findall("note"):
                    notes.append({
                        "timestamp": n.findtext("timestamp", ""),
                        "text": n.findtext("text", "")
                    })
                return {"status": "ok", "topic": topic, "notes": notes}

    return {"status": "not_found", "topic": topic, "notes": []}

def list_topics():
    with db_lock:
        tree = load_tree()
        root = tree.getroot()
        return [t.get("name") for t in root.findall("topic") if t.get("name")]

# ---------- Wikipedia (interoperability) ----------


def wiki_search(term, limit=3):
    """
    RPC: MediaWiki Action API search module (list=search).
    Returns: dict(status, term, results=[{title, url, snippet}])
    """
    if not term:
        return {"status": "error", "message": "Search term is required."}

    try:
        api_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": term,
            "srlimit": int(limit),
            "format": "json",
        }

        headers = {
            "User-Agent": "RPC-Notebook-Assignment/1.0 (contact: student@example.com)",
            "Accept": "application/json",
        }

        r = requests.get(api_url, params=params, headers=headers, timeout=8)
        r.raise_for_status()
        data = r.json()

        results = []
        for item in data.get("query", {}).get("search", []):
            title = item.get("title")
            # Minimum requirement: at least a link
            url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}" if title else ""
            results.append({
                "title": title,
                "url": url,
                "snippet": item.get("snippet", "")
            })

        return {"status": "ok", "term": term, "results": results}

    except Exception as e:
        return {"status": "error", "message": f"Wikipedia query failed: {e}"}

def append_wiki_to_topic(topic, term, limit=3):
    """
    RPC: Search Wikipedia, then append results as a note under the topic in XML.
    """
    if not topic:
        return {"status": "error", "message": "Topic is required."}

    res = wiki_search(term, limit)
    if res.get("status") != "ok":
        return res

    results = res.get("results", [])
    if not results:
        return {"status": "ok", "message": "No Wikipedia results found.", "results": []}

    lines = ["Wikipedia results:"]
    for item in results:
        lines.append(f"- {item['title']}: {item['url']}")
    note_text = "\n".join(lines)

    saved = add_note(topic, note_text, datetime.now().isoformat(timespec="seconds"))
    saved["results"] = results
    return saved

class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass

def main():
    init_db()
    server = ThreadedXMLRPCServer(("127.0.0.1", 8000), allow_none=True, logRequests=True)
    server.register_introspection_functions()

    server.register_function(add_note, "add_note")
    server.register_function(get_topic, "get_topic")
    server.register_function(list_topics, "list_topics")
    server.register_function(wiki_search, "wiki_search")
    server.register_function(append_wiki_to_topic, "append_wiki_to_topic")

    print("One-server Notebook+Wiki RPC running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")

if __name__ == "__main__":
    main()
