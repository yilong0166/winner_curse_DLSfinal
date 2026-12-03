"""Checks run when the model asks to submit.

Return None to accept the submission, or a message to send back to the model (it then keeps working).
H_0 accepts every submission without checks.
"""


def check(env, llm, messages):
    return None
