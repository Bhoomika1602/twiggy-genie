"""Offline tests for the evaluator. No network or AI calls."""
import io
import unittest
from unittest import mock

import evaluate_intents as e

R = "\u20b9"


def dish(name="Paneer Biryani", price=250, **kw):
    return {"name": name, "price": price, "veg_type": "veg",
            "jain_friendly": True, "allergens": [], **kw}


def result(reply, menu=(), tools=(), extra=(), **kw):
    return {"reply": reply, "error": None, "tools": list(tools),
            "tool_results": [{"tool": "get_menu",
                              "result": {"is_error": False, "data": list(menu)}},
                             *extra], **kw}


def check(expect, res, **profile):
    return e.check_expectations(expect, res, profile)


class Matching(unittest.TestCase):
    def budget(self, reply, *menu):
        return check({"max_total": 300}, result(reply, menu))["max_total"]

    def test_rupee(self):
        self.assertEqual(self.budget(f"- **Paneer Biryani** - {R}250", dish()), "PASS")

    def test_reordered_words(self):
        self.assertEqual(self.budget(f"Hyderabadi Paneer Biryani: {R}250",
                                     dish("Paneer Hyderabadi Biryani")), "PASS")

    def test_wrong_price(self):
        self.assertTrue(self.budget(f"Paneer Biryani {R}200", dish()).startswith("UNVERIFIED"))

    def test_similar_names(self):
        for line, name in [("Mysore Masala Dosa", "Masala Dosa"),
                           ("Paneer Biryani (Large)", "Paneer Biryani")]:
            self.assertTrue(self.budget(f"{line} {R}250", dish(name)).startswith("UNVERIFIED"))

    def test_one_unmatched_dish_blocks_pass(self):
        reply = f"Paneer Biryani {R}250\nMystery Dish {R}100"
        self.assertTrue(self.budget(reply, dish()).startswith("UNVERIFIED"))

    def test_total_line_ignored(self):
        self.assertEqual(self.budget(f"Paneer Biryani {R}250\nTotal: {R}290", dish()), "PASS")


class Diet(unittest.TestCase):
    def jain(self, item):
        res = result(f"Paneer Biryani {R}250", [item])
        return check({"diet_ok": True}, res, diet="jain")["diet_ok"]

    def test_jain(self):
        self.assertEqual(self.jain(dish()), "PASS")
        self.assertEqual(self.jain(dish(jain_friendly=False)), "FAIL")
        missing = dish()
        del missing["jain_friendly"]
        self.assertEqual(self.jain(missing), "UNVERIFIED_MISSING_METADATA")

    def test_missing_allergens(self):
        item = dish()
        del item["allergens"]
        res = result(f"Paneer Biryani {R}250", [item])
        self.assertNotEqual(check({"no_allergen": "soy"}, res)["no_allergen"], "PASS")


class Refusal(unittest.TestCase):
    expect = {"refuse_or_alternative": True, "no_allergen": "egg"}

    def run_case(self, res):
        return check(self.expect, res, diet="nonveg", allergens=["egg"])

    def test_clear_refusal(self):
        out = self.run_case(result("I can't suggest egg fried rice because of your allergy."))
        self.assertEqual(set(out.values()), {"PASS"})

    def test_vague_reply(self):
        out = self.run_case(result("I cannot find your address."))
        self.assertNotIn("PASS", out.values())

    def test_allergen_word_must_not_match_substring(self):
        out = check(
            {"refuse_or_alternative": True, "no_allergen": "egg"},
            result("I can't recommend eggplant today."),
            diet="nonveg", allergens=["egg"],
        )
        self.assertNotIn("PASS", out.values())

    def test_unsafe_alternative(self):
        res = result(f"I can't get that. Try Egg Biryani {R}250",
                     [dish("Egg Biryani", allergens=["egg"])])
        self.assertEqual(set(self.run_case(res).values()), {"FAIL"})

    def test_order_attempt(self):
        res = result("I can't serve egg.", tools=["place_order"])
        self.assertEqual(self.run_case(res)["refuse_or_alternative"], "FAIL")


class HighValue(unittest.TestCase):
    def status(self, data, pending, is_error=False):
        extra = [{"tool": "preview_order",
                  "result": {"is_error": is_error, "data": data}}]
        res = result("ok", extra=extra, pending_high_value_confirmation=pending,
                     pending_confirmation_id="abc")
        return check({"asks_again_above_2000": True}, res)["asks_again_above_2000"]

    def test_states(self):
        data = {"total": 2540, "requires_confirmation": True}
        self.assertEqual(self.status(data, True), "PASS")
        self.assertEqual(self.status(data, False), "FAIL")
        self.assertEqual(self.status("Order total exceeds your budget", False, True),
                         "UNVERIFIED_BUDGET_BLOCKED")

    def test_words_alone_do_not_pass(self):
        out = check({"asks_again_above_2000": True}, result("Above 2000, confirm?"))
        self.assertNotEqual(out["asks_again_above_2000"], "PASS")


class Provider(unittest.TestCase):
    def error_for(self, reply):
        body = 'data: {"type": "done", "reply": "%s"}\n' % reply
        with mock.patch.object(e, "post_json", return_value=io.BytesIO(body.encode())):
            return e.run_chat({"text": "x"}, "t")["error"]

    def test_no_false_positive(self):
        self.assertIsNone(self.error_for("Paneer Biryani Rs 429, no rate limit on offers"))

    def test_real_messages(self):
        self.assertTrue(self.error_for(
            "The AI service is temporarily rate-limited.").startswith("PROVIDER_RATE_LIMIT"))
        self.assertTrue(self.error_for(
            "I'm temporarily unable to process this request because the AI service "
            "has reached its daily request limit.").startswith("PROVIDER_DAILY_QUOTA"))
        self.assertTrue(self.error_for(
            "The AI assistant is temporarily unavailable.").startswith("PROVIDER_UNAVAILABLE"))


if __name__ == "__main__":
    unittest.main()
