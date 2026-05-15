import unittest

from fable.ir.schema import Program
from fable.ir.validator import ValidationError, validate_program


class ValidatorTest(unittest.TestCase):
    def test_valid_program_passes(self):
        program = Program.from_dict(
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
                    {
                        "kind": "print",
                        "value": {"kind": "var", "name": "num_out"},
                    },
                ]
            }
        )

        self.assertIs(validate_program(program), program)

    def test_type_error_fails(self):
        program = Program.from_dict(
            {
                "program": [
                    {"kind": "input", "name": "str_in", "type": "string"},
                    {
                        "kind": "assign",
                        "name": "num_out",
                        "value": {
                            "kind": "binary",
                            "op": "mul",
                            "left": {"kind": "var", "name": "str_in"},
                            "right": {"kind": "var", "name": "str_in"},
                        },
                    },
                ]
            }
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_undefined_variable_fails(self):
        program = Program.from_dict(
            {
                "program": [
                    {
                        "kind": "print",
                        "value": {"kind": "var", "name": "missing"},
                    }
                ]
            }
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_duplicate_variable_fails(self):
        program = Program.from_dict(
            {
                "program": [
                    {"kind": "input", "name": "num_in", "type": "int"},
                    {
                        "kind": "assign",
                        "name": "num_in",
                        "value": {"kind": "literal", "value": 1},
                    },
                ]
            }
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_if_condition_must_be_bool(self):
        program = Program.from_dict(
            {
                "program": [
                    {
                        "kind": "assign",
                        "name": "message",
                        "value": {
                            "kind": "if",
                            "cond": {"kind": "literal", "value": 1},
                            "then": {"kind": "literal", "value": "yes"},
                            "else": {"kind": "literal", "value": "no"},
                        },
                    }
                ]
            }
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_repeat_body_keeps_sequential_symbols(self):
        program = Program.from_dict(
            {
                "program": [
                    {"kind": "input", "name": "count", "type": "int"},
                    {
                        "kind": "repeat",
                        "count": {"kind": "var", "name": "count"},
                        "body": [
                            {
                                "kind": "assign",
                                "name": "message",
                                "value": {"kind": "literal", "value": "ok"},
                            },
                            {
                                "kind": "print",
                                "value": {"kind": "var", "name": "message"},
                            },
                        ],
                    },
                ]
            }
        )

        self.assertIs(validate_program(program), program)


if __name__ == "__main__":
    unittest.main()
