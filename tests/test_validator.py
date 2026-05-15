import unittest

from fable.ir.schema import InputSpec, Program, Step
from fable.ir.validator import ValidationError, validate_program


class ValidatorTest(unittest.TestCase):
    def test_valid_program_passes(self):
        program = Program(
            inputs=[
                InputSpec(name="num_in", type="int"),
                InputSpec(name="str_in", type="string"),
            ],
            steps=[
                Step(op="double_int", source="num_in", target="num_out"),
                Step(op="double_string", source="str_in", target="str_out"),
                Step(op="repeat_print", text="str_out", count="num_out"),
            ],
        )

        self.assertIs(validate_program(program), program)

    def test_type_error_fails(self):
        program = Program(
            inputs=[InputSpec(name="str_in", type="string")],
            steps=[Step(op="double_int", source="str_in", target="num_out")],
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_undefined_variable_fails(self):
        program = Program(
            inputs=[],
            steps=[Step(op="double_int", source="num_in", target="num_out")],
        )

        with self.assertRaises(ValidationError):
            validate_program(program)

    def test_duplicate_variable_fails(self):
        program = Program(
            inputs=[InputSpec(name="num_in", type="int")],
            steps=[Step(op="double_int", source="num_in", target="num_in")],
        )

        with self.assertRaises(ValidationError):
            validate_program(program)


if __name__ == "__main__":
    unittest.main()
