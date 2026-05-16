import json
import unittest

from fable.parser.llm_parser import DEFAULT_MAX_NEW_TOKENS, LlmParser, LlmParserError


class FakeClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate(self, model, prompt, options=None):
        self.calls.append((model, prompt, options))
        return self.response


class LlmParserTest(unittest.TestCase):
    def test_empty_source_uses_llm_response(self):
        client = FakeClient('{"program":[]}')

        result = LlmParser(model="fake-model", client=client).parse("  \n\t")

        self.assertEqual(result.ir.to_dict(), {"program": []})
        self.assertEqual(result.logs, ["llm:transformers:fake-model -> IR"])
        self.assertEqual(len(client.calls), 1)
        self.assertIn("원문에 없는 입력, 변수, 연산, 출력은 절대 추측하지 않는다", client.calls[0][1])
        self.assertIn('{"program":[]}', client.calls[0][1])
        self.assertIn('"kind":"while"', client.calls[0][1])
        self.assertIn('"op":"add"|"sub"|"mul"|"mod"', client.calls[0][1])
        self.assertIn("compact JSON", client.calls[0][1])
        self.assertIn("원문에 입력 사건이 하나뿐이면 input statement도 하나만 만든다", client.calls[0][1])
        self.assertIn("repeat가 아니라 while", client.calls[0][1])
        self.assertIn('{"kind":"print","value":expression}', client.calls[0][1])
        self.assertIn("print.end가 없으면 줄바꿈을 출력한다", client.calls[0][1])
        self.assertIn('"첫 번째 숫자", "두 번째 숫자"', client.calls[0][1])
        self.assertIn("단순히", client.calls[0][1])
        self.assertIn("반복된 문자열을 기억했다", client.calls[0][1])
        self.assertIn("function", client.calls[0][1])
        self.assertIn("call", client.calls[0][1])
        self.assertIn("return", client.calls[0][1])
        self.assertNotIn("예제 A", client.calls[0][1])
        self.assertNotIn("예제 B", client.calls[0][1])
        self.assertNotIn("예제 C", client.calls[0][1])
        self.assertNotIn("SOURCE:", client.calls[0][1])
        self.assertNotIn("IR: {", client.calls[0][1])
        self.assertIn("<SOURCE>", client.calls[0][1])

    def test_parses_transformers_json_response(self):
        response = json.dumps(
            {
                "program": [
                    {"kind": "input", "name": "num_in", "type": "int"},
                    {
                        "kind": "assign",
                        "name": "num_out",
                        "value": {
                            "kind": "binary",
                            "op": "mul",
                            "left": {"kind": "var", "name": "num_in"},
                            "right": {"kind": "literal", "value": 2},
                        },
                    },
                ]
            }
        )
        client = FakeClient(response)

        result = LlmParser(model="local-small", client=client).parse("친구는 어떤 숫자를 넣자고 말했다.")

        self.assertEqual(result.ir.statements[0]["name"], "num_in")
        self.assertEqual(result.ir.statements[1]["kind"], "assign")
        self.assertEqual(result.logs, ["llm:transformers:local-small -> IR"])
        self.assertEqual(client.calls[0][0], "local-small")
        self.assertEqual(client.calls[0][2]["max_new_tokens"], DEFAULT_MAX_NEW_TOKENS)

    def test_extracts_json_object_from_text(self):
        response = '결과입니다.\n{"program":[]}\n끝.'

        result = LlmParser(model="local-small", client=FakeClient(response)).parse("아무 일도 없었다.")

        self.assertEqual(result.ir.to_dict(), {"program": []})
        self.assertEqual(result.warnings, ["llm:non-empty-source -> empty IR"])

    def test_uses_default_model_when_model_is_omitted(self):
        response = '{"program":[]}'
        client = FakeClient(response)

        result = LlmParser(client=client).parse("아무 일도 없었다.")

        self.assertEqual(result.ir.to_dict(), {"program": []})
        self.assertTrue(client.calls[0][0])

    def test_ollama_provider_is_still_supported(self):
        response = '{"program":[]}'

        result = LlmParser(model="local-small", provider="ollama", client=FakeClient(response)).parse("아무 일도 없었다.")

        self.assertEqual(result.logs, ["llm:ollama:local-small -> IR"])

    def test_malformed_json_error_includes_response_tail(self):
        parser = LlmParser(model="local-small", client=FakeClient('{"program":[}'))

        with self.assertRaisesRegex(LlmParserError, "response tail"):
            parser.parse("아이는 숫자를 들었다.")


if __name__ == "__main__":
    unittest.main()
