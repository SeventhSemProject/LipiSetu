import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from lipisetu.contracts import AnswerType, Passage
from lipisetu.pipeline.extractive import ExtractiveAnswerer
from lipisetu.query import QueryProcessor, load_query_config
from lipisetu.rag.answerer import GroundedAnswerer, Rejected, load_answerer, parse_reply
from lipisetu.rag.client import ChatClient
from lipisetu.rag.config import GeneratorConfig, load_rag_config
from lipisetu.rag.prompt import NOT_FOUND, build_messages


def passage(pid, text):
    return Passage(
        pid=pid, title=pid, text=text, url="https://example.org", wiki_revid=1, n_words=5
    )


PASSAGES = [
    passage("p1", "सगरमाथा अग्लो हिमाल हो। यो नेपालमा छ।"),
    passage("p2", "कोशी ठूलो नदी हो।"),
]


@pytest.fixture(scope="module")
def query():
    return QueryProcessor(load_query_config(), _NoModel()).process("सगरमाथा कहाँ छ?")


class _NoModel:
    def candidates(self, words, k):
        return [() for _ in words]


class Reply:
    def __init__(self, reply):
        self.reply = reply

    def complete(self, messages):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.mark.parametrize(
    ("reply", "text", "cited"),
    [
        ("सगरमाथा नेपालमा छ [1]।", "सगरमाथा नेपालमा छ [1]।", ["p1"]),
        ("सगरमाथा नेपालमा छ।[१]", "सगरमाथा नेपालमा छ। [1]", ["p1"]),
        ("दुवै नेपालमा छन् [2, 1]।", "दुवै नेपालमा छन् [2] [1]।", ["p2", "p1"]),
        ("सगरमाथा नेपालमा छ [1] [7]।", "सगरमाथा नेपालमा छ [1]।", ["p1"]),
        ("<think>hmm</think>सगरमाथा नेपालमा छ [1]।", "सगरमाथा नेपालमा छ [1]।", ["p1"]),
        (NOT_FOUND + " [1]", NOT_FOUND, []),
        ("दिइएका अनुच्छेदहरूमा उचाइको कुनै जानकारी छैन। [1]", NOT_FOUND, []),
    ],
)
def test_good_replies(reply, text, cited):
    answer = parse_reply(reply, [p.pid for p in PASSAGES])
    assert (answer.text, answer.citations) == (text, cited)
    assert answer.answer_type is AnswerType.GENERATED


@pytest.mark.parametrize(
    "reply",
    ["", "सगरमाथा नेपालमा छ।", "सगरमाथा नेपालमा छ [9]।", "Sagarmatha Nepal ma cha [1]", "[1]"],
)
def test_bad_replies_are_rejected(reply):
    with pytest.raises(Rejected):
        parse_reply(reply, [p.pid for p in PASSAGES])


@pytest.mark.parametrize("reply", [OSError("no server"), TimeoutError(), "no citation"])
def test_problems_give_an_extractive_answer(query, reply):
    answer = GroundedAnswerer(Reply(reply), load_rag_config()).answer(query, PASSAGES)
    assert answer.answer_type is AnswerType.EXTRACTIVE
    assert answer.citations == ["p1"]


def test_prompt_numbers_the_passages_and_cuts_long_ones(query):
    long = passage("p3", "शब्द " * 1000)
    system, user = build_messages(query, [*PASSAGES, long], max_chars=300)
    assert system["role"] == "system"
    assert "[2] p2: कोशी" in user["content"]
    assert query.normalized in user["content"]
    assert len(user["content"]) < 700


def test_no_generator_means_extractive(monkeypatch):
    monkeypatch.setenv("RAG_GENERATOR", "none")
    assert isinstance(load_answerer(), ExtractiveAnswerer)


@pytest.fixture
def server():
    """A chat server that answers after `server.delay` seconds."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.server.body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            time.sleep(self.server.delay)
            reply = {"choices": [{"message": {"content": "सगरमाथा नेपालमा छ [1]।"}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    httpd.delay = 0.0
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd
    httpd.shutdown()


def client(server, timeout):
    url = f"http://127.0.0.1:{server.server_port}/v1"
    extra = {"chat_template_kwargs": {"enable_thinking": False}}
    return ChatClient(GeneratorConfig(url=url, model="m", extra_body=extra), timeout, 64)


def test_client_talks_to_a_chat_server(server, query):
    answer = GroundedAnswerer(client(server, 5), load_rag_config()).answer(query, PASSAGES)
    assert answer.answer_type is AnswerType.GENERATED
    assert answer.citations == ["p1"]
    assert server.body["temperature"] == 0
    assert server.body["chat_template_kwargs"] == {"enable_thinking": False}


def test_a_slow_generator_is_given_up(server):
    server.delay = 1.0
    start = time.perf_counter()
    with pytest.raises(TimeoutError):
        client(server, 0.2).complete([{"role": "user", "content": "?"}])
    assert time.perf_counter() - start < 0.8
