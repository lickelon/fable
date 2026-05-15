import json
import unittest

from fable.parser.llm_parser import LlmParser, LlmParserError


class FakeClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate(self, model, prompt, options=None):
        self.calls.append((model, prompt, options))
        return self.response


class LlmParserTest(unittest.TestCase):
    def test_parses_transformers_json_response(self):
        response = json.dumps(
            {
                "program": {
                    "inputs": [{"name": "num_in", "type": "int"}],
                    "steps": [{"op": "double_int", "from": "num_in", "to": "num_out"}],
                }
            }
        )
        client = FakeClient(response)

        result = LlmParser(model="local-small", client=client).parse("친구는 어떤 숫자를 넣자고 말했다.")

        self.assertEqual(result.ir.inputs[0].name, "num_in")
        self.assertEqual(result.ir.steps[0].op, "double_int")
        self.assertEqual(result.logs, ["llm:transformers:local-small -> IR"])
        self.assertEqual(client.calls[0][0], "local-small")

    def test_extracts_json_object_from_text(self):
        response = '결과입니다.\n{"program":{"inputs":[],"steps":[]}}\n끝.'

        result = LlmParser(model="local-small", client=FakeClient(response)).parse("아무 일도 없었다.")

        self.assertEqual(result.ir.to_dict(), {"program": {"inputs": [], "steps": []}})

    def test_uses_default_model_when_model_is_omitted(self):
        response = '{"program":{"inputs":[],"steps":[]}}'
        client = FakeClient(response)

        result = LlmParser(client=client).parse("아무 일도 없었다.")

        self.assertEqual(result.ir.to_dict(), {"program": {"inputs": [], "steps": []}})
        self.assertTrue(client.calls[0][0])

    def test_ollama_provider_is_still_supported(self):
        response = '{"program":{"inputs":[],"steps":[]}}'

        result = LlmParser(model="local-small", provider="ollama", client=FakeClient(response)).parse("아무 일도 없었다.")

        self.assertEqual(result.logs, ["llm:ollama:local-small -> IR"])


if __name__ == "__main__":
    unittest.main()
