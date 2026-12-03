# -*- coding: utf-8 -*-
import gc
import itertools
import os
import random
import re
import collections
import math
import statistics
import string
import time
import weakref

from hypothesis import assume, given
import hypothesis.strategies as st
from hypothesis import find, settings, Verbosity
from hypothesis.strategies import lists, integers

import pytest

import unittest
import strgen
from strgen import BufferedSecureRandom
from strgen import StringGenerator as SG

SPECIAL_CHARACTERS = "{}[]()|&$-\\"


def remove_special(s) -> str:
    for c in SPECIAL_CHARACTERS:
        s = s.replace(c, "")
    return s


class CustomBadRandomizer:
    pass


class CustomRandomizer(random.Random):
    def choice(self, s):
        return super().choice(s)

    def shuffle(self, s):
        return super().shuffle(s)

    def randint(self, a, b):
        return super().randint(a, b)


class TestSG(unittest.TestCase):
    @given(st.text(min_size=2, max_size=100), st.integers(min_value=10, max_value=1000))
    @settings(verbosity=Verbosity.verbose)
    def test_unicode_strings(self, s, i):
        s = remove_special(s)
        if s:
            p = f"[{s}]{{10}}"
            print(p)
            r = SG(p).render()
            # print(r)
            assert r

    @given(st.characters(blacklist_characters=SPECIAL_CHARACTERS), st.integers())
    @settings(verbosity=Verbosity.verbose)
    def test_single_characters(self, s, i):
        p = f"[{s}]{{10}}"
        r = SG(p).render()
        # print(r)
        assert r

    def test_string_generator(self):
        """Test various templates."""
        test_list = [
            r"[a-z][\c]{10}(.|_)[\c]{5:10}@[\c]{3:12}.(com|net|org)",
            r"[\[\]\(\)\{\}\&\|\-\$_+=;'\"<>,.?:!#%^`~*@\\\]OC",
            r"[a-z\d\d\d\d]{8}",
            r"[\l]{6:10}&[\d]{2}",
            r"([a-z]{4}|[0-9]{9})",
            r"[\d]&[\c]&[\w\p]{6}",
        ]

        for t in test_list:
            result = SG(t).render()
            self.assertIsNotNone(result)

    def test_unicode_literals(self):
        """Test that Unicode literal strings are rendered correctly."""
        unicode_strings = [
            r"idzie wąż wąską dróżką",
            r"༣ཁངཱུངྵ",
            r"ᚠᚳᛦᛰ",
        ]

        for template in unicode_strings:
            result = SG(template).render()
            self.assertEqual(result, template)
            self.assertIsInstance(result, str)

    def test_unicode_character_class(self):
        """Test Unicode character class ranges."""
        template = r"[ą-ż]{8}"
        result = SG(template).render()

        self.assertIsInstance(result, str)
        self.assertEqual(len(result), 8)

        # Verify all characters are in the expected Unicode range
        for char in result:
            self.assertGreaterEqual(ord(char), ord("ą"))
            self.assertLessEqual(ord(char), ord("ż"))

    def test_render_list_email_template(self):
        """Test render_list with email-like template."""
        template = r"[a-z][\c]{10}(.|_)[\c]{5:10}@[\c]{3:12}.(com|net|org)"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_mixed_alphanumeric(self):
        """Test render_list with mixed alphanumeric template."""
        template = r"[a-z\d\d\d\d]{8}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_letter_digit_combination_colon(self):
        """Test render_list with letter-digit combination using colon range syntax."""
        template = r"[\l]{6:10}&[\d]{2}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_letter_digit_combination_hyphen(self):
        """Test render_list with letter-digit combination using hyphen range syntax."""
        template = r"[\l]{6-10}&[\d]{2}"  # support both hyphen and colon for ranges
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_alternation(self):
        """Test render_list with alternation (OR) operator."""
        template = r"([a-z]{4}|[0-9]{9})"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_mixed_character_classes(self):
        """Test render_list with mixed character classes and & operator."""
        template = r"[\d]&[\c]&[\w\p]{6}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_single_character_class(self):
        """Test render_list with single character class."""
        template = r"[\w\p]"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_fixed_length_character_class(self):
        """Test render_list with fixed length character class."""
        template = r"[\w\p]{6}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_negative_quantifier(self):
        """Test render_list with negative quantifier."""
        template = r"[\w\p]{-6}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_open_ended_quantifier(self):
        """Test render_list with open-ended quantifier."""
        template = r"[\w\p]{:6}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_list_zero_to_n_quantifier(self):
        """Test render_list with zero-to-n quantifier."""
        template = r"[\w\p]{0:6}"
        list_length = 10
        result = SG(template).render_list(list_length)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), list_length)

    def test_render_set(self):
        set_length = 100
        p = r"[a-z][\c]{10}(.|_)[\c]{5:10}@[\c]{3:12}.(com|net|org)"
        result = SG(p).render_set(set_length)
        self.assertTrue(isinstance(result, set))
        self.assertTrue(len(result) == set_length)

    def test_list_progress(self):
        """Check if the progress indicator actually works"""

        list_length = 10

        progress_states = []

        def progress_callback(current, total):
            progress_state = "{current}/{total}".format(**locals())
            progress_states.append(progress_state)

        SG(r"[a-z\d\d\d\d]{8}").render_list(list_length, progress_callback=progress_callback)

        # Length of list of progress states should match length of
        # requested strings
        self.assertTrue(len(progress_states) == list_length)

        # Check the first and the last item for the sake of completeness
        self.assertEqual(progress_states[0], "1/10")
        self.assertEqual(progress_states[-1], "10/10")

    def test_syntax_exception(self):
        """Make sure syntax errors in template are caught."""
        test_list = [
            r"[a-z]{a}",  # not a valid quantifier
            r"[a-]",  # invalid class range
            r"[[1-9]",  # unescaped chars
            r"((foo)(bar)))",  # extra parens
            #  r"foo&",  # binary operator error
            #  r"|foo",  # binary operator error
            r"[\w]{10:}",  # cannot have open range in quantifier
        ]
        for t in test_list:
            # using 2.7 specific context manager here
            # so, test won't work on < 2.7 but everything else should do
            # with self.assertRaises(SG.SyntaxError) as context:
            #    SG(t).render()
            with self.assertRaises(SG.SyntaxError):
                SG(t).render()

    def test_uniqueness_error(self):
        """Make sure we throw an exception if we can't generate list."""
        t = "[123]"
        self.assertRaises(
            SG.UniquenessError,
            lambda: SG(t).render_list(100, unique=True),
        )

    def test_escaping(self):
        test_list = [
            r"[\[\]]",
            r"\{\}",
            r"[\[\]\(\)\{\}\&\|\-\$_+=;'\"<>,.?:!#%^`~*@]{10}",
        ]

        for t in test_list:
            result = SG(t).render()
            self.assertIsNotNone(result)

    def test_literals(self):
        """Test various literals."""
        test_list = [r"hel-lo[\w]{8}", r"hello:[\w]{8}", r"-hello-[\w]{8}"]

        for t in test_list:
            result = SG(t).render()
            self.assertIsNotNone(result)

    def test_forward_slash(self):
        result = SG(r"[\\]").render()
        self.assertEqual(result, "\\")

    def test_capital_u(self):
        result = SG(r"[\U]{10}").render()
        assert len(result) == 10
        assert result.isupper()

    def test_source(self):
        # you can pass a function
        SG("blah${names}").render(names=lambda: random.choice(["1", "2", "3"]))

        # you can pass a generator
        SG("generator: ${names}").render(names=(lambda: (yield "somestring"))())

        # range to list
        SG("generator: ${names}").render(names=list(range(10)))

    def test_unseeded_randomizer(self):
        # provide a seed to get consistent results
        pattern = r"[\w]{10}&([\d]{10}|M3W9MF_lH3906I14O50)"

        sg = SG(pattern)
        s1 = sg.render()
        sg = SG(pattern)
        s2 = sg.render()
        assert s1 != s2

        sg = SG(pattern)
        list1 = sg.render_list(100)
        sg = SG(pattern)
        list2 = sg.render_list(100)
        assert collections.Counter(list1) != collections.Counter(list2)

    def test_seeded_randomizer(self):
        # provide a seed to get consistent results
        pattern = r"[\w]{10}&([\d]{10}|M3W9MF_lH3906I14O50)"

        for seed in [random.randint(1, 100000000) for _ in range(100)]:
            sg = SG(pattern, seed=seed)
            s1 = sg.render()
            sg = SG(pattern, seed=seed)
            s2 = sg.render()
            assert s1 == s2

            sg = SG(pattern, seed=seed)
            list1 = sg.render_list(100)
            sg = SG(pattern, seed=seed)
            list2 = sg.render_list(100)
            assert collections.Counter(list1) == collections.Counter(list2)

    def test_buffered_secure_randomizer(self):
        """BufferedSecureRandom is reachable via SG and drives every path."""
        # Reachable without an extra import.
        rng = SG.BufferedSecureRandom
        from strgen import BufferedSecureRandom as ModuleLevel

        assert rng is ModuleLevel

        # Satisfies the randomizer contract.
        instance = rng()
        for method in ("randint", "choice", "choices", "shuffle"):
            assert hasattr(instance, method)

        # Fixed-length class (choices path).
        result = SG(r"[\d]{10}", randomizer=rng()).render_set(2000)
        assert len(result) == 2000
        assert all(len(s) == 10 and s.isdigit() for s in result)

        # Range quantifier (randint -> getrandbits path). A tiny buffer on a
        # single reused instance forces many refills across the 200 renders.
        ranged_sg = SG(r"[\d]{2:5}", randomizer=rng(bufsize=64))
        ranged = [ranged_sg.render() for _ in range(200)]
        assert all(2 <= len(s) <= 5 for s in ranged)

        # Seeding is a no-op: two instances still differ.
        a = SG(r"[\w]{16}", randomizer=rng()).render()
        b = SG(r"[\w]{16}", randomizer=rng()).render()
        assert a != b

        # The fast choices override (byte rejection sampling) is unbiased.
        # Reuse one generator so the 1 MB buffer is allocated once.
        digit_sg = SG(r"[\d]", randomizer=rng())
        counts = collections.Counter(digit_sg.render() for _ in range(20000))
        assert set(counts) == set("0123456789")
        # each digit within a generous band around the 2000 expected
        assert all(1700 < c < 2300 for c in counts.values())

        # Alphabets larger than one byte fall back to the standard path.
        big = SG(r"[Ā-Ԁ]{4}", randomizer=rng()).render()
        assert len(big) == 4

    def test_randomizer_is_per_instance(self):
        """Each generator owns its randomizer.

        Previously the randomizer was a class attribute, so constructing a
        second generator clobbered the RNG of every existing one. This
        interleaves two seeded instances and asserts each stays independent.
        """
        pattern = r"[\w]{20}"

        a = SG(pattern, seed=1)
        b = SG(pattern, seed=2)

        # Interleave renders across the two instances.
        a_first = a.render()
        b.render()
        a_second = a.render()

        # 'a' must behave exactly like a standalone seed=1 generator,
        # unaffected by 'b' having been constructed and used in between.
        ref = SG(pattern, seed=1)
        assert a_first == ref.render()
        assert a_second == ref.render()

    def test_custom_bad_randomizer(self):
        """A randomizer missing required methods is rejected at construction."""
        pattern = r"[\w]{10}&([\d]{10}|M3W9MF_lH3906I14O50)"
        with self.assertRaises(TypeError):
            SG(pattern, randomizer=CustomBadRandomizer())

    def test_custom_randomizer(self):
        pattern = r"[\w]{10}&([\d]{10}|M3W9MF_lH3906I14O50)"
        sg = SG(pattern, randomizer=CustomRandomizer())
        assert len(sg.render())

    def test_dump(self):
        """make sure dump method works."""
        SG(r"[\w]{8}").dump()

    def test_str(self):
        str(SG(r"[\w]{8}"))

    def test_repr(self):
        repr(SG(r"[\w]{8}"))

    def test_counts(self):
        assert SG(r"1&abc").count() == len(SG(r"1&abc").render_set(24))
        assert SG(r"[\u\d]{2}|[abc]{3}", uaf=100).count() == len(
            SG(r"[\u\d]{2}|[abc]{3}", uaf=100).render_list(1323, unique=True)
        )

    def test_count_and_operator(self):
        """count() over '&' is deterministic and counts distinct strings."""
        # Fixed (literal) operands: distinct permutations of "1abc" = 4! = 24.
        sg = SG(r"1&abc")
        assert sg.count() == 24
        assert sg.count() == len(sg.render_set(24))

        # Deterministic across repeated calls. Previously this rendered once and
        # counted that single sample, so the value varied with the random draw.
        assert len({SG(r"1&abc").count() for _ in range(20)}) == 1

        # Operands that can vary are counted as distinct strings: here every
        # 3-digit string.
        sg = SG(r"[\d]{2}&[\d]{1}")
        assert sg.count() == 1000
        assert sg.count() == len(sg.render_set(1000))

    def test_probabilistic_or(self):
        d = SG("0|1|2|3|4|5|6|7|8|9").render_list(10000)
        d = [int(d) for d in d]
        # statistics.mean(d)
        # quantiles are not available in python 3.6, 3.7
        # q = statistics.quantiles(d, n=4)
        # # we expect: [2.0, 4.0, 7.0]
        # assert q[0] == 2.0
        # assert q[2] == 7.0
        # # the middle quantile can be 4.0 or 5.0
        # # because 4.5 is the mean
        # assert q[1] == 4.0 or q[1] == 5.0

        # Correct:
        # SG('1|2|3[abc]{1}'
        # ['1c', '2b', '1b', '2c', '2c', '3c', '3c', '2b', '1c', '1c']

        # NOT Correct:
        # SG('1|2|[abc]{1}'
        # ['1c', '2b', '1b', '2c', '2c', '3c', '3c', '2b', '1c', '1c']


class TestParserRegressions(unittest.TestCase):
    """Regression tests for parser defects.

    These assert the *intended* behavior and are expected to fail until the
    parser/escape handling is fixed. Each maps to a demonstrated bug.
    """

    def test_escaped_non_meta_in_literal_not_doubled(self):
        """`\\a` should be a literal 'a', not 'aa'.

        getLiteral re-adds the escaped char because the loop variable still
        holds it after consumption.
        """
        self.assertEqual(SG(r"\a").render(), "a")
        self.assertEqual(SG(r"foo\bar").render(), "foobar")

    def test_escaped_backslash_literal(self):
        """An escaped backslash is a single literal backslash."""
        self.assertEqual(SG(r"\\x").render(), "\\x")
        self.assertEqual(SG(r"a\\b").render(), "a\\b")

    def test_escaped_backslash_before_class(self):
        """A literal backslash immediately before a character class must parse.

        `\\[abc]` => one backslash followed by one of a/b/c.
        """
        result = SG(r"\\[abc]").render()
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], "\\")
        self.assertIn(result[1], "abc")

    def test_escaped_backslash_before_class_with_prefix(self):
        result = SG(r"x\\[ab]").render()
        self.assertEqual(len(result), 3)
        self.assertEqual(result[:2], "x\\")
        self.assertIn(result[2], "ab")

    def test_source_at_start_of_pattern(self):
        """A `${name}` source at index 0 must render (last() is None there)."""
        self.assertEqual(SG(r"${names}").render(names=["A"]), "A")

    def test_empty_class_raises_syntax_error(self):
        """An empty character class is a template error, not a randrange crash."""
        for t in (r"[]", r"[]{3}"):
            with self.assertRaises(SG.SyntaxError):
                SG(t).render()

    def test_parse_errors_are_syntax_errors(self):
        """Malformed templates raise SG.SyntaxError, not bare Exception/TypeError."""
        for t in (r"[a]{", r"[a]{1", r"${ }", r"${1bad}"):
            with self.assertRaises(SG.SyntaxError):
                SG(t).render()

    def test_existing_syntax_errors_still_raise(self):
        """Baselines that already raise SG.SyntaxError; lock them in."""
        for t in (r"[a]{x}", r"[a-]", r"[\w]{10:}"):
            with self.assertRaises(SG.SyntaxError):
                SG(t).render()


# ---------------------------------------------------------------------------
# Model-based property tests: explore the template *input space*.
#
# A Hypothesis strategy builds random templates bottom-up and, alongside each
# template string, an independent model of what it must produce:
#
#   regex     -- every render must fullmatch it
#   outputs   -- the exact set of possible renders, when small enough to list
#   gen_count -- the exact value count() must return (None: must raise)
#
# Line coverage says every branch ran; this says the generator is right across
# combinations of escapes, ranges, shortcuts, quantifiers, nesting and operators
# that nobody would write out by hand.
# ---------------------------------------------------------------------------

MAX_OUTPUTS = 500  # list the output set exhaustively only up to this size
MAX_BAGS = 2000  # track the character multisets only up to this many

# gen_count: what count() should return, or None if the model cannot say.
# bags: the character multisets (as sorted strings) the node can produce, or
#   None if too many; '&' is counted from these, independently of strgen.
# distinct: gen_count is the number of distinct strings, not just of fillings.
Model = collections.namedtuple("Model", "template regex outputs gen_count min_len max_len bags distinct")


def escape_template(text) -> str:
    """Backslash-escape every template metacharacter in text."""
    return "".join("\\" + c if c in SPECIAL_CHARACTERS else c for c in text)


def bounded_product(sets):
    """Concatenations of one member from each set, or None if too many."""
    if any(s is None for s in sets):
        return None
    size = 1
    for s in sets:
        size *= len(s)
    if size > MAX_OUTPUTS:
        return None
    return frozenset("".join(parts) for parts in itertools.product(*sets))


def bag_sums(bag_sets):
    """Multisets made by joining one bag from each set, or None if too many."""
    if any(s is None for s in bag_sets):
        return None
    size = 1
    for s in bag_sets:
        size *= len(s)
    if size > 10 * MAX_BAGS:
        return None
    bags = frozenset("".join(sorted("".join(parts))) for parts in itertools.product(*bag_sets))
    return bags if len(bags) <= MAX_BAGS else None


def arrangements(bag) -> int:
    """Distinct orderings of a multiset: len! / prod(multiplicity!)."""
    n = math.factorial(len(bag))
    for k in collections.Counter(bag).values():
        n //= math.factorial(k)
    return n


# Any character except surrogates (which cannot be encoded) may appear in a
# literal or class, metacharacters included, as long as they are escaped.
ANY_CHAR = st.characters(blacklist_categories=("Cs",))
# Unescaped range endpoints must not be metacharacters.
RANGE_START = st.sampled_from(string.ascii_letters + string.digits)


@st.composite
def literal_models(draw):
    text = draw(st.text(ANY_CHAR, min_size=1, max_size=5))
    bags = frozenset(["".join(sorted(text))])
    return Model(escape_template(text), re.escape(text), frozenset([text]), 1, len(text), len(text), bags, True)


@st.composite
def class_member(draw):
    """One piece of a [...] class: (template text, characters it contributes)."""
    kind = draw(st.sampled_from(["char", "range", "shortcut"]))
    if kind == "char":
        c = draw(ANY_CHAR)
        return escape_template(c), c
    if kind == "range":
        start = draw(RANGE_START)
        end = chr(ord(start) + draw(st.integers(0, 10)))
        assume(end not in SPECIAL_CHARACTERS)
        chars = "".join(map(chr, range(ord(start), ord(end) + 1)))
        if draw(st.booleans()):
            start, end = end, start  # z-a is accepted and means a-z
        return f"{start}-{end}", chars
    code = draw(st.sampled_from(sorted(SG.string_code)))
    return "\\" + code, SG.string_code[code]


@st.composite
def class_models(draw):
    members = draw(st.lists(class_member(), min_size=1, max_size=3))
    body = "".join(t for t, _ in members)
    # Repeats are kept: count() uses the class length as the alphabet size, so a
    # class like [a\d1] really does have 12 options, with '1' weighted double.
    alphabet = "".join(c for _, c in members)
    distinct = sorted(set(alphabet))

    form = draw(st.sampled_from(["none", "exact", "colon", "hyphen", "open"]))
    if form == "none":
        lo = hi = 1
        quantifier = ""
    elif form == "exact":
        lo = hi = draw(st.integers(0, 3))
        quantifier = "{%d}" % hi
    elif form == "open":  # {:n} means {0:n}
        lo, hi = 0, draw(st.integers(0, 3))
        quantifier = "{:%d}" % hi
    else:
        lo = draw(st.integers(0, 3))
        hi = draw(st.integers(lo, 3))
        quantifier = "{%d%s%d}" % (lo, ":" if form == "colon" else "-", hi)

    if sum(len(distinct) ** r for r in range(lo, hi + 1)) <= MAX_OUTPUTS:
        outputs = frozenset("".join(p) for r in range(lo, hi + 1) for p in itertools.product(distinct, repeat=r))
    else:
        outputs = None
    n = len(distinct)
    if (
        sum(math.factorial(n + r - 1) // (math.factorial(r) * math.factorial(n - 1)) for r in range(lo, hi + 1))
        <= MAX_BAGS
    ):
        bags = frozenset(
            "".join(c) for r in range(lo, hi + 1) for c in itertools.combinations_with_replacement(distinct, r)
        )
    else:
        bags = None
    regex = "(?:%s){%d,%d}" % ("|".join(map(re.escape, distinct)), lo, hi)
    gen_count = sum(len(alphabet) ** r for r in range(lo, hi + 1))
    return Model(f"[{body}]{quantifier}", regex, outputs, gen_count, lo, hi, bags, len(alphabet) == n)


def sequence_model(children):
    counts = [c.gen_count for c in children]
    gen_count = None
    if None not in counts:
        gen_count = 1
        for c in counts:
            gen_count *= c
    return Model(
        "".join(c.template for c in children),
        "".join(c.regex for c in children),
        bounded_product([c.outputs for c in children]),
        gen_count,
        sum(c.min_len for c in children),
        sum(c.max_len for c in children),
        bag_sums([c.bags for c in children]),
        False,  # [a]{0:1}[a]{0:1} fills 4 ways but gives 3 strings
    )


def alternation_model(children):
    # Each operand is parenthesised: '|' binds only to the adjacent node.
    outputs = None
    if all(c.outputs is not None for c in children):
        outputs = frozenset().union(*(c.outputs for c in children))
    counts = [c.gen_count for c in children]
    bags = None
    if all(c.bags is not None for c in children):
        bags = frozenset().union(*(c.bags for c in children))
    return Model(
        "(%s)" % "|".join("(%s)" % c.template for c in children),
        "(?:%s)" % "|".join("(?:%s)" % c.regex for c in children),
        outputs,
        None if None in counts else sum(counts),
        min(c.min_len for c in children),
        max(c.max_len for c in children),
        bags,
        False,  # branches may overlap
    )


def permutation_model(children):
    outputs = None
    combos = bounded_product([c.outputs for c in children])
    if combos is not None and all(len(s) <= 6 for s in combos):
        perms = set()
        for s in combos:
            perms.update("".join(p) for p in itertools.permutations(s))
        if len(perms) <= MAX_OUTPUTS:
            outputs = frozenset(perms)
    # '&' counts distinct strings: every arrangement of every multiset of
    # characters the operands can produce together.
    bags = bag_sums([c.bags for c in children])
    gen_count = None if bags is None else sum(arrangements(b) for b in bags)
    lo = sum(c.min_len for c in children)
    hi = sum(c.max_len for c in children)
    return Model(
        "(%s)" % "&".join("(%s)" % c.template for c in children),
        # a shuffle has no compact regex; check length here, exact set via outputs
        "(?s:.{%d,%d})" % (lo, hi),
        outputs,
        gen_count,
        lo,
        hi,
        bags,
        True,
    )


def _combine(children):
    group = st.lists(children, min_size=2, max_size=3)
    return st.one_of(
        group.map(sequence_model),
        group.map(alternation_model),
        group.map(permutation_model),
    )


template_models = st.recursive(st.one_of(literal_models(), class_models()), _combine, max_leaves=6)


@given(template_models, st.integers(min_value=0, max_value=2**32))
@settings(max_examples=400, deadline=None)
def test_model_renders_match(model, seed):
    """Every render fits the model's regex, length bounds and output set."""
    sg = SG(model.template, seed=seed)
    for _ in range(25):
        s = sg.render()
        assert re.fullmatch(model.regex, s), (model.template, s)
        assert model.min_len <= len(s) <= model.max_len
        if model.outputs is not None:
            assert s in model.outputs, (model.template, s)


@given(template_models)
@settings(max_examples=400, deadline=None)
def test_model_count(model):
    """count() equals the model's count: distinct strings for '&', fillings elsewhere."""
    try:
        count = SG(model.template).count()
    except NotImplementedError as exc:
        # Even a small '&' can split the alphabet into many groups when large
        # classes overlap, e.g. (12[\W])&([0;]{3}[:a-a]{0:3}[\r]{2}) needs about
        # 209,000 steps. Raising past SHUFFLE_COUNT_BUDGET is the documented outcome.
        assert "SHUFFLE_COUNT_BUDGET" in str(exc)
        return
    if model.gen_count is not None:
        assert count == model.gen_count
    if model.outputs is not None:
        # count() measures ways to fill the template, so never undercounts...
        assert count >= len(model.outputs)
        if model.distinct:
            # ...and is exact where the model says so ('&', literals, plain classes)
            assert count == len(model.outputs)


@given(template_models)
@settings(max_examples=200, deadline=None)
def test_model_all_outputs_reachable(model):
    """With a small output space, every listed output is actually produced."""
    assume(model.outputs is not None and len(model.outputs) <= 20)
    sg = SG(model.template, seed=12345)
    seen = {sg.render() for _ in range(3000)}
    assert seen == model.outputs


@given(template_models, st.integers(min_value=0, max_value=2**64))
@settings(max_examples=200, deadline=None)
def test_model_seeded_determinism(model, seed):
    """Same seed, same renders, for any template and any seed including 0."""
    a = SG(model.template, seed=seed).render_list(10)
    b = SG(model.template, seed=seed).render_list(10)
    assert a == b


@given(template_models, st.integers(min_value=0, max_value=1000))
@settings(max_examples=100, deadline=None)
def test_model_count_leaves_rng_untouched(model, seed):
    """Calling count() must not shift a seeded generator's subsequent output."""
    counted = SG(model.template, seed=seed)
    try:
        counted.count()
    except NotImplementedError:
        pass
    assert counted.render_list(5) == SG(model.template, seed=seed).render_list(5)


@given(st.text(ANY_CHAR, max_size=40))
def test_escaped_text_round_trips(text):
    """Any text, metacharacters included, renders back exactly once escaped."""
    assert SG(escape_template(text)).render() == text


# ---------------------------------------------------------------------------
# Exact count() for '&': brute force on small templates, and the feasibility
# test that the counter rests on checked against exhaustive assignment.
# ---------------------------------------------------------------------------


def brute_shuffle_count(operand_values) -> int:
    """Distinct strings from shuffling together one value of each operand."""
    bags = {"".join(sorted("".join(combo))) for combo in itertools.product(*operand_values)}
    return len({"".join(p) for bag in bags for p in itertools.permutations(bag)})


@st.composite
def small_class(draw):
    """A class over a few overlapping letters, repeats allowed: (template, values, max length)."""
    alphabet = draw(st.text("abcd", min_size=1, max_size=4))
    if draw(st.booleans()):
        lo = hi = draw(st.integers(0, 3))
        quantifier = "{%d}" % hi
    else:
        lo = draw(st.integers(0, 3))
        hi = draw(st.integers(lo, 3))
        quantifier = "{%d:%d}" % (lo, hi)
    values = {"".join(p) for r in range(lo, hi + 1) for p in itertools.product(set(alphabet), repeat=r)}
    return f"[{alphabet}]{quantifier}", values, hi


@st.composite
def small_literal(draw):
    text = draw(st.text("abcd", min_size=1, max_size=3))
    return text, {text}, len(text)


@st.composite
def small_alternation(draw):
    branches = draw(st.lists(st.one_of(small_literal(), small_class()), min_size=2, max_size=2))
    template = "|".join("(%s)" % t for t, _, _ in branches)
    return template, set().union(*(v for _, v, _ in branches)), max(n for _, _, n in branches)


@given(st.lists(st.one_of(small_class(), small_literal(), small_alternation()), min_size=2, max_size=3))
@settings(max_examples=300, deadline=None)
def test_shuffle_count_matches_brute_force(operands):
    assume(sum(n for _, _, n in operands) <= 6)  # at most 6! orderings per multiset
    template = "&".join("(%s)" % t for t, _, _ in operands)
    assert SG(template).count() == brute_shuffle_count([v for _, v, _ in operands]), template


def feasible_by_assignment(x, sigs, lo, hi) -> bool:
    """Try every way of handing group i's x[i] characters to the operands in sigs[i]."""
    per_group = []
    for xi, s in zip(x, sigs, strict=True):
        targets = sorted(s)
        ways = [split for split in itertools.product(range(xi + 1), repeat=len(targets)) if sum(split) == xi]
        per_group.append([dict(zip(targets, split, strict=True)) for split in ways])
    for choice in itertools.product(*per_group):
        got = [sum(share.get(j, 0) for share in choice) for j in range(len(lo))]
        if all(a <= g <= b for a, g, b in zip(lo, got, hi, strict=True)):
            return True
    return False


@st.composite
def flow_problems(draw):
    k = draw(st.integers(1, 3))
    m = draw(st.integers(1, 4))
    sigs = [frozenset(draw(st.sets(st.integers(0, k - 1)))) for _ in range(m)]
    x = [draw(st.integers(0, 3)) for _ in range(m)]
    lo = [draw(st.integers(0, 4)) for _ in range(k)]
    hi = [a + draw(st.integers(0, 3)) for a in lo]
    return x, sigs, lo, hi


@given(flow_problems())
@settings(max_examples=1000, deadline=None)
def test_shuffle_feasible_matches_exhaustive_assignment(problem):
    """The Hall-type conditions agree with trying every assignment, length ranges included."""
    assert strgen._shuffle_feasible(*problem) == feasible_by_assignment(*problem), problem


@given(st.lists(st.tuples(st.integers(0, 3), st.integers(0, 3)).map(sorted), max_size=4), st.integers(0, 12))
def test_bounded_composition_count_matches_enumeration(bounds, top):
    expected = sum(len(list(strgen._bounded_compositions(total, bounds))) for total in range(top + 1))
    assert strgen._count_bounded_compositions(bounds, 0, top) == expected


@pytest.mark.parametrize(
    "template, expected",
    [
        (r"[ab]&[bc]", 7),
        (r"[ab]&[ab]", 4),
        (r"[aab]&c", 4),  # the class is a set: ac ca bc cb
        (r"[\d]{2}&[\d]{1}", 1000),  # every 3-digit string
        (r"[a]{1:2}&[a]{1:2}", 3),
        (r"(ab|[cd])&a", 7),  # aab aba baa, ac ca ad da
        (r"x([ab]&(c[ab]))", 12),  # nested sequence inside '&'
        (r"[ab]&([bc]&c)", 15),  # nested '&' flattens into the outer one
        (r"[ab]{0}&[cd]{0}", 1),
    ],
)
def test_shuffle_count_regressions(template, expected):
    assert SG(template).count() == expected


def test_shuffle_count_large_alphabet_is_fast():
    start = time.perf_counter()
    assert SG(r"[\w\p]{10}&[\p]{2}").count() == 452712008749262032601088
    assert time.perf_counter() - start < 1


# Deeply nested alternation: a tree of dependent choices (environment, region,
# zone, role). See "A nested example" in docs/syntax.md.
VALID_HOSTNAME = re.compile(
    r"(prod|stage)-(eu-(west-[123]|central-1)|us-(east-[12]|west-2)|ap-(south-1|northeast-[12]))"
    r"-(web|api|db-(primary|replica-[1-3]))[0-9]{2}"
)
HOSTNAME_GROUPED = (
    r"(prod|stage)-((eu-((west-(1|2|3))|(central-1)))|(us-((east-(1|2))|(west-2)))"
    r"|(ap-((south-1)|(northeast-(1|2)))))-((web)|(api)|(db-((primary)|(replica-[1-3]))))[0-9]{2}"
)
HOSTNAME_UNGROUPED = (
    r"(prod|stage)-(eu-(west-(1|2|3)|central-1)|us-(east-(1|2)|west-2)|ap-(south-1|northeast-(1|2)))"
    r"-(web|api|db-(primary|replica-[1-3]))[0-9]{2}"
)


def test_nested_alternation_fully_grouped():
    """With every multi-element alternative in its own group, only valid hostnames come out.

    This holds whatever '|' binds to, because the grouping is explicit.
    """
    sg = SG(HOSTNAME_GROUPED, seed=1)
    # 2 environments x 10 zones x 6 roles x 100 suffixes
    assert sg.count() == 12000
    renders = sg.render_list(3000)
    assert all(VALID_HOSTNAME.fullmatch(s) for s in renders), [s for s in renders if not VALID_HOSTNAME.fullmatch(s)]
    # drop the environment and the numeric suffix; every zone/role pair is reachable
    zones_and_roles = {s.split("-", 1)[1][:-2] for s in renders}
    assert len(zones_and_roles) == 10 * 6


def test_nested_alternation_ungrouped_binds_single_elements():
    """Pin the current meaning of '|': it takes one element on each side.

    In 'west-(1|2|3)|central-1' the choice is between the group '(1|2|3)' and the
    literal 'central-1'; 'west-' is always produced. Likewise 'web|api|db-' is a
    three-way choice of literals and the following group is always produced. So the
    regex-style template over-generates. If the meaning of '|' changes, change
    this test and the "How operators group" section of docs/syntax.md together.
    """
    sg = SG(HOSTNAME_UNGROUPED, seed=1)
    assert sg.count() == 288000
    renders = sg.render_list(200)
    assert not all(VALID_HOSTNAME.fullmatch(s) for s in renders)
    assert any("west-central-1" in s for s in renders)
    assert any(re.search(r"-(web|api)(primary|replica)", s) for s in renders)


def test_shuffle_count_over_budget_raises(capsys):
    template = r"[ab]{0:9}&[bc]{0:9}&[cd]{0:9}&[de]{0:9}"
    with pytest.raises(NotImplementedError, match="SHUFFLE_COUNT_BUDGET"):
        SG(template).count()
    SG(template).dump()
    assert "Potential outcome count: n/a" in capsys.readouterr().out


def test_shuffle_count_source_operand_raises():
    with pytest.raises(NotImplementedError):
        SG(r"${v}&[ab]").count(v=["x"])


def test_shuffle_count_leaves_rng_untouched():
    template = r"[ab]{1:3}&([cd]|e)&f"
    counted = SG(template, seed=7)
    counted.count()
    assert counted.render_list(20) == SG(template, seed=7).render_list(20)


# ---------------------------------------------------------------------------
# Fuzzing: arbitrary input must parse or raise SG.SyntaxError -- nothing else.
# ---------------------------------------------------------------------------

# Weighted towards template syntax so the fuzzer reaches deep into the parser.
TEMPLATE_ALPHABET = st.sampled_from(list(SPECIAL_CHARACTERS) + list("ab09:-_ dw$\\") + ["²", "é", "\n"])


def max_quantifier(node) -> int:
    if isinstance(node, SG.Sequence):
        return max((max_quantifier(child) for child in node.seq), default=0)
    if isinstance(node, SG.CharacterSet):
        return node.cnt
    return 0


@given(st.one_of(st.text(TEMPLATE_ALPHABET, max_size=30), st.text(max_size=30)))
@settings(max_examples=1000, deadline=None)
def test_fuzz_parse_or_syntax_error(text):
    try:
        sg = SG(text)
    except SG.SyntaxError:
        return
    assume(max_quantifier(sg.seq) <= 1000)  # a valid {99999999} is just slow
    assert isinstance(sg.render(), str)
    assert isinstance(sg.render_list(3), list)
    try:
        assert sg.count() >= 1
    except NotImplementedError:
        pass  # sources, or a '&' over the counting budget


# ---------------------------------------------------------------------------
# Targeted regressions for specific defects.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("code", sorted(SG.string_code))
def test_shortcut_draws_only_from_its_set(code):
    result = SG(r"[\%s]{200}" % code, seed=1).render()
    assert len(result) == 200
    assert set(result) <= set(SG.string_code[code])


def test_seed_zero_is_deterministic():
    assert SG(r"[\w]{20}", seed=0).render() == SG(r"[\w]{20}", seed=0).render()
    assert isinstance(SG(r"[\w]", seed=0).randomizer, random.Random)
    assert not isinstance(SG(r"[\w]", seed=0).randomizer, random.SystemRandom)


def test_randomizer_missing_choices_rejected():
    class NoChoices:
        randint = choice = shuffle = staticmethod(lambda *a: None)

    with pytest.raises(TypeError):
        SG(r"[\w]", randomizer=NoChoices())


@pytest.mark.parametrize("template", [r"[a]{5:2}", r"[a]{3-1}"])
def test_reversed_quantifier_is_syntax_error(template):
    with pytest.raises(SG.SyntaxError):
        SG(template)


@pytest.mark.parametrize("template", [r"[a]{²}", r"[a]{1:٣}", r"[a]{½}"])
def test_non_ascii_digit_quantifier_is_syntax_error(template):
    with pytest.raises(SG.SyntaxError):
        SG(template)


def test_character_range_too_large_is_syntax_error():
    with pytest.raises(SG.SyntaxError):
        SG("[\u0000-￿]")


def test_reversed_character_range_equals_forward():
    assert SG(r"[z-a]").seq.seq[0].chars == SG(r"[a-z]").seq.seq[0].chars == string.ascii_lowercase


def test_trailing_backslash_is_dropped():
    assert SG("abc\\").render() == "abc"


def test_unterminated_class_renders_zero_or_one_char():
    """Long-standing lenient behaviour; locked in so a change is deliberate."""
    results = set(SG(r"[ab", seed=3).render_list(200))
    assert results == {"", "a", "b"}


@pytest.mark.parametrize("template", [r"(abc", r"abc)", r"a{b", r"a}b", r"a$b", r"[a(b]", r"${", r"${a"])
def test_more_syntax_errors(template):
    with pytest.raises(SG.SyntaxError):
        SG(template)


def test_source_str_and_repr():
    node = SG(r"${names}").seq.seq[0]
    assert str(node) == "${names}"
    assert repr(node) == "Source: names"


@pytest.mark.parametrize(
    "value, allowed",
    [
        (["a", "b"], {"a", "b"}),
        (("a", "b"), {"a", "b"}),
        ({"a", "b"}, {"a", "b"}),
        (frozenset({"a", "b"}), {"a", "b"}),
        ({1, "x"}, {"1", "x"}),  # unsortable set still works
        (lambda: "called", {"called"}),
        (42, {"42"}),
    ],
)
def test_source_value_types(value, allowed):
    assert SG(r"${v}").render(v=value) in allowed


def test_source_iterators_advance():
    sg = SG(r"${v}")
    for it in (iter(["a", "b"]), (x for x in ["a", "b"]), itertools.cycle(["a", "b"])):
        assert [sg.render(v=it), sg.render(v=it)] == ["a", "b"]


def test_source_set_is_seed_deterministic():
    values = {"alpha", "beta", "gamma", "delta"}
    a = [SG(r"${v}", seed=9).render(v=values) for _ in range(5)]
    b = [SG(r"${v}", seed=9).render(v=values) for _ in range(5)]
    assert a == b


def test_missing_source_renders_empty():
    """Current behaviour: an unknown source name renders as ''. Locked in."""
    assert SG(r"a${missing}b").render() == "ab"


def test_dump_prints_tree_and_handles_uncountable(capsys):
    assert SG(r"x${v}").dump(v=["y"]) == "xy"
    out = capsys.readouterr().out
    assert "$v" in out
    assert "Potential outcome count: n/a" in out


def test_dump_with_cnt_returns_list(capsys):
    result = SG(r"[ab]{2}").dump(cnt=3)
    assert len(result) == 3
    assert "Potential outcome count: 4" in capsys.readouterr().out


def test_node_reprs():
    sg = SG(r"a[b]{2}(c|d)(e&f)")
    lit, cls, (alt,), (perm,) = (n if not isinstance(n, SG.Sequence) else n.seq for n in sg.seq.seq)
    assert (str(lit), repr(lit)) == ("a", "Literal: a")
    assert "start=-1, cnt=2, chars=b" in str(cls)
    assert (str(alt), repr(alt)) == ("OR", "SequenceOR")
    assert (str(perm), repr(perm)) == ("AND", "SequenceAND")
    assert repr(sg) == "StringGenerator, a[b]{2}(c|d)(e&f), SystemRandom"


def test_render_list_unique_returns_distinct_in_order():
    result = SG(r"[\d]{3}", seed=4).render_list(500, unique=True)
    assert len(result) == len(set(result)) == 500


def test_uaf_bounds_attempts():
    # 10 possible outputs: 10 unique are reachable with a generous factor...
    assert len(SG(r"[\d]", uaf=1000, seed=1).render_list(10, unique=True)) == 10
    # ...but 11 never are
    with pytest.raises(SG.UniquenessError):
        SG(r"[\d]", uaf=1000).render_list(11, unique=True)


def test_render_set_raises_on_infeasible_template():
    """Only 9 strings exist, so asking for 100 must raise, not hang."""
    with pytest.raises(SG.UniquenessError):
        SG("[123]{2}").render_set(100)


def test_render_set_can_exhaust_sample_space():
    assert SG("[123]{2}", seed=1).render_set(9) == {a + b for a in "123" for b in "123"}


def test_render_set_stall_limit():
    """Raise after unique_attempts_factor * max(cnt, 1000) fruitless draws in a row."""
    calls = []

    def constant():
        calls.append(1)
        return "x"

    with pytest.raises(SG.UniquenessError):
        SG("${n}", uaf=3).render_set(2, n=constant)
    # first round: 2 draws, 1 new string; then 1-draw rounds until 3 * 1000 stall
    assert len(calls) == 2 + 3000


@given(template_models)
@settings(max_examples=50, deadline=None)
def test_model_render_set_feasibility(model):
    """render_set returns the whole output space, and raises if asked for more."""
    assume(model.outputs is not None and len(model.outputs) <= 20)
    assert SG(model.template, seed=7).render_set(len(model.outputs)) == model.outputs
    with pytest.raises(SG.UniquenessError):
        SG(model.template, seed=7).render_set(len(model.outputs) + 1)


# ----- BufferedSecureRandom --------------------------------------------------


def test_buffered_random_primitives():
    rng = BufferedSecureRandom(bufsize=32)
    assert all(0.0 <= rng.random() < 1.0 for _ in range(1000))
    assert all(0 <= rng.getrandbits(5) < 32 for _ in range(1000))
    assert rng.getrandbits(1000).bit_length() <= 1000
    with pytest.raises(ValueError):
        rng.getrandbits(0)
    with pytest.raises(NotImplementedError):
        rng.getstate()
    with pytest.raises(NotImplementedError):
        rng.setstate(None)
    rng.seed(1)  # no-op, must not raise


def test_buffered_choices_fallbacks():
    rng = BufferedSecureRandom()
    assert rng.choices("ab", weights=[0, 1], k=20) == ["b"] * 20
    assert rng.choices("ab", cum_weights=[1, 1], k=5) == ["a"] * 5
    assert len(rng.choices(range(1000), k=50)) == 50
    with pytest.raises(IndexError):
        rng.choices("", k=1)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires os.fork")
def test_buffered_random_fork_does_not_share_buffer():
    """A forked child must not replay the parent's buffered entropy."""
    rng = BufferedSecureRandom()
    rng.random()  # fill the buffer before forking
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:  # child
        try:
            os.write(write_fd, rng._take(32))
        finally:
            os._exit(0)
    os.close(write_fd)
    os.waitpid(pid, 0)
    child_bytes = os.read(read_fd, 32)
    os.close(read_fd)
    assert len(child_bytes) == 32
    assert child_bytes != rng._take(32)


def test_buffered_random_instances_are_not_leaked():
    """The fork registry holds instances weakly, so they are still collected."""
    rng = BufferedSecureRandom(bufsize=16)
    ref = weakref.ref(rng)
    assert rng in strgen._buffered_instances
    del rng
    gc.collect()
    assert ref() is None


if __name__ == "__main__":
    unittest.main()
