# Copyright (c) 2013-2020, Paul Wolf
# All rights reserved.

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are
# met:

# 1. Redistributions of source code must retain the above copyright
# notice, this list of conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright
# notice, this list of conditions and the following disclaimer in the
# documentation and/or other materials provided with the distribution.

# 3. Neither the name of Yewleaf Ltd. nor the names of its contributors
# may be used to endorse or promote products derived from this software
# without specific prior written permission.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
# A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
# HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
# SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
# LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
# DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
# THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

# Original author: paul.wolf@yewleaf.com


import collections.abc
import itertools
import os
import random
import string
import threading
import types
import typing
import weakref
from abc import ABC, abstractmethod
from collections import Counter, namedtuple
from math import factorial

__version__ = "0.5.1"
__author__ = "Paul Wolf"
__license__ = "BSD"


# A lexer token. ``type`` is one of the structural kinds (LBRACKET, PIPE, ...)
# or "CHAR"/"EOF". ``escaped`` is only meaningful for CHAR tokens and records
# whether the character came from a backslash escape, so the parser can tell a
# literal "[" from a class opener without ever re-examining backslashes.
Token = namedtuple("Token", ["type", "value", "escaped"], defaults=[False])


def permutation_count(s):
    """Return the number of different permutations of s.
    math.perm does not exist before P3.8.
    https://codereview.stackexchange.com/questions/132704/counting-permutations-without-repetitions-for-a-number-or-a-string
    """
    c = 1
    for i in Counter(s).values():
        c *= factorial(i)
    return factorial(len(s)) // c


# Caps the work count() may do for one '&' over operands that can vary: the
# number of splits it evaluates (ways to share a total length among character
# groups), each weighted by the operand subsets its feasibility check
# examines, summed over the '|' branch choices. Over budget, count() raises
# NotImplementedError instead of running for minutes.
SHUFFLE_COUNT_BUDGET = 200_000


def _shuffle_feasible(x, sigs, lo, hi):
    """Can group counts x be shared out among operands within their bounds?

    Group i supplies exactly x[i] characters and may give them only to the
    operands in sigs[i] (a set of operand indices); operand j must receive
    between lo[j] and hi[j] characters. This is a flow problem with lower
    bounds, and by Hoffman's circulation theorem it is feasible exactly when,
    for every set T of operands:

    (a) the supply that can reach T covers T's minimums, and
    (b) the supply that can reach only T fits within T's maximums.

    T = {} in (b) says a group no operand accepts must supply nothing.
    """
    if any(xi and not s for xi, s in zip(x, sigs, strict=True)):
        return False
    if not sum(lo) <= sum(x) <= sum(hi):
        return False
    k = len(lo)
    for r in range(1, k + 1):
        for subset in itertools.combinations(range(k), r):
            T = frozenset(subset)
            reach = sum(xi for xi, s in zip(x, sigs, strict=True) if s & T)
            only = sum(xi for xi, s in zip(x, sigs, strict=True) if s <= T)
            if sum(lo[j] for j in T) > reach or only > sum(hi[j] for j in T):
                return False
    return True


def _bounded_compositions(total, bounds):
    """Yield every tuple x with sum(x) == total and lo <= x[i] <= hi for (lo, hi) = bounds[i]."""
    min_rest = [0] * (len(bounds) + 1)
    max_rest = [0] * (len(bounds) + 1)
    for i in reversed(range(len(bounds))):
        min_rest[i] = min_rest[i + 1] + bounds[i][0]
        max_rest[i] = max_rest[i + 1] + bounds[i][1]
    x = []

    def extend(i, remaining):
        if i == len(bounds):
            yield tuple(x)
            return
        lo, hi = bounds[i]
        for v in range(max(lo, remaining - max_rest[i + 1]), min(hi, remaining - min_rest[i + 1]) + 1):
            x.append(v)
            yield from extend(i + 1, remaining - v)
            x.pop()

    if min_rest[0] <= total <= max_rest[0]:
        yield from extend(0, total)


def _count_bounded_compositions(bounds, lo_total, hi_total):
    """How many tuples _bounded_compositions yields over totals lo_total..hi_total."""
    ways = [1]  # ways[t]: tuples so far that sum to t
    for lo, hi in bounds:
        prefix = [0]  # itertools.accumulate(initial=) needs Python 3.8
        for w in ways:
            prefix.append(prefix[-1] + w)
        top = len(ways) - 1
        ways = [prefix[min(t - lo, top) + 1] - prefix[max(t - hi, 0)] if t >= lo else 0 for t in range(top + hi + 1)]
    return sum(ways[lo_total : hi_total + 1])


def _count_shuffle(options):
    """Count the distinct strings that '&' can produce.

    options lists the ways the '&' can be filled in: one list per choice of
    '|' branches, each a list of (chars, lo, hi) entries meaning "lo to hi
    characters drawn from chars". The output is every arrangement of the
    characters drawn, so a string can be produced exactly when its characters
    can be shared out among the entries of some option.

    Characters that belong to the same entries are interchangeable, so the
    alphabet is grouped by membership and the count is a sum, over the ways
    to split each length L among the groups, of the strings with that split:
    L! / prod(x_i!) * prod(size_i ** x_i), for the splits that pass
    _shuffle_feasible for some option.
    """
    # Canonical options: entries with the same characters merge, since two
    # operands drawing from one set take any total between their summed bounds.
    canonical = set()
    for entries in options:
        merged = {}
        for chars, lo, hi in entries:
            key = "".join(sorted(set(chars)))
            if key:
                old_lo, old_hi = merged.get(key, (0, 0))
                merged[key] = (old_lo + lo, old_hi + hi)
            elif lo:
                break  # an entry that needs characters from an empty set
        else:
            canonical.add(tuple(sorted((key, lo, hi) for key, (lo, hi) in merged.items())))
    if not canonical:
        return 0

    charsets = sorted({key for entries in canonical for key, _, _ in entries})
    index = {key: i for i, key in enumerate(charsets)}
    options = [[(index[key], lo, hi) for key, lo, hi in entries] for entries in sorted(canonical)]
    sig_sizes = Counter(frozenset(i for i, cs in enumerate(charsets) if ch in cs) for ch in set("".join(charsets)))
    sigs = list(sig_sizes)
    sizes = [sig_sizes[s] for s in sigs]
    # A charset that is exactly one group (it holds the whole group and nothing
    # else) can draw from nowhere else; a literal character is always one.
    owner = {i: g for g, s in enumerate(sigs) for i in s if len(charsets[i]) == sizes[g]}

    # Per option, each group's count lies between what the entries it owns
    # must take and what all entries that accept it can take. A fixed entry
    # with an owner takes a known number of that group's characters, so it is
    # subtracted and the Hall checks run on the rest.
    plans = []
    for entries in options:
        bounds = [
            (sum(lo for i, lo, _ in entries if owner.get(i) == g), sum(hi for i, _, hi in entries if i in s))
            for g, s in enumerate(sigs)
        ]
        taken = [0] * len(sigs)
        rest = []
        for i, lo, hi in entries:
            if lo == hi and i in owner:
                taken[owner[i]] += lo
            else:
                rest.append((i, lo, hi))
        position = {i: j for j, (i, _, _) in enumerate(rest)}
        rest_sigs = [frozenset(position[i] for i in s if i in position) for s in sigs]
        lengths = (sum(lo for _, lo, _ in entries), sum(hi for _, _, hi in entries))
        splits = _count_bounded_compositions(bounds, *lengths)
        plans.append((splits * 2 ** len(rest), bounds, lengths, taken, rest_sigs, rest))

    work = sum(plan[0] for plan in plans)
    if work > SHUFFLE_COUNT_BUDGET:
        raise NotImplementedError(
            f"count() for this '&' would take {work} steps, over the budget of "
            f"{SHUFFLE_COUNT_BUDGET} set by strgen.SHUFFLE_COUNT_BUDGET"
        )

    # A string counts once if any option can produce it, so collect the
    # feasible splits across options before adding up their strings.
    feasible = set()
    for _, bounds, (min_len, max_len), taken, rest_sigs, rest in plans:
        lo = [lo for _, lo, _ in rest]
        hi = [hi for _, _, hi in rest]
        for length in range(min_len, max_len + 1):
            for x in _bounded_compositions(length, bounds):
                if x not in feasible and _shuffle_feasible(
                    [xi - t for xi, t in zip(x, taken, strict=True)], rest_sigs, lo, hi
                ):
                    feasible.add(x)

    total = 0
    for x in feasible:
        term = factorial(sum(x))
        for xi, size in zip(x, sizes, strict=True):
            term = term // factorial(xi) * size**xi
        total += term
    return total


def randomizer_factory(seed) -> random.Random:
    """Return class instance that will provide randint, choice, shuffle.

    If there is a seed, we need to use Random. ``0`` is a valid seed, so test
    against None rather than truthiness.

    """
    if seed is not None:
        return random.Random(seed)
    return random.SystemRandom()


class BufferedSecureRandom(random.Random):
    """Cryptographically secure RNG that buffers ``os.urandom`` in bulk.

    ``random.SystemRandom`` reads from the OS entropy pool on every draw, which
    means one syscall per random value. Generating large batches (e.g.
    ``render_set(1_000_000)``) then spends most of its time in the kernel.

    This class draws the exact same entropy -- raw ``os.urandom`` bytes, each
    consumed once and never expanded by a userspace PRNG -- but reads it in big
    chunks, amortizing the syscall across many values. It is therefore as
    secure as ``SystemRandom`` (suitable for tokens, passwords, keys) while
    being substantially faster for bulk generation.

    Pass it via the ``randomizer`` argument; it is reachable without an extra
    import as ``StringGenerator.BufferedSecureRandom``::

        SG(r"[\\w\\p]{32}", randomizer=SG.BufferedSecureRandom()).render_set(50000)

    Being entropy-based, it ignores seeding.

    An instance is safe to share between threads (buffer access is locked) and
    across ``os.fork()``: a forked child discards the buffer it inherited, so
    parent and child never hand out the same bytes.
    """

    def __init__(self, bufsize=1 << 20):
        self._buf = b""
        self._i = 0
        self._bufsize = bufsize
        self._lock = threading.Lock()
        super().__init__()
        _buffered_instances.add(self)

    def _reset_after_fork(self):
        """Drop entropy inherited from the parent process; it is not ours to use."""
        self._buf = b""
        self._i = 0
        # the parent may have held the lock at fork time; never inherit that
        self._lock = threading.Lock()

    def _take(self, n):
        """Return n fresh random bytes, refilling the buffer when needed."""
        with self._lock:
            if self._i + n > len(self._buf):
                self._buf = os.urandom(max(n, self._bufsize))
                self._i = 0
            chunk = self._buf[self._i : self._i + n]
            self._i += n
            return chunk

    def random(self):
        """Return a 53-bit float in [0.0, 1.0), as SystemRandom.random does."""
        return (int.from_bytes(self._take(7), "big") >> 3) * (2.0**-53)

    def getrandbits(self, k):
        if k <= 0:
            raise ValueError("number of bits must be greater than zero")
        nbytes = (k + 7) // 8
        return int.from_bytes(self._take(nbytes), "big") >> (nbytes * 8 - k)

    def choices(self, population, weights=None, *, cum_weights=None, k=1):
        """Unweighted draws map bytes straight to indices via rejection
        sampling, skipping the per-pick float construction in random(). This is
        the hot path for character sets and is several times faster. Weighted
        draws, an empty population, or alphabets larger than one byte fall back
        to the standard implementation (which still uses our random()).
        """
        n = len(population)
        if weights is not None or cum_weights is not None or n == 0 or n > 256:
            return super().choices(population, weights, cum_weights=cum_weights, k=k)
        limit = 256 - (256 % n)  # largest multiple of n <= 256; reject above it for uniformity
        out = []
        append = out.append
        take = self._take
        while len(out) < k:
            for byte in take(k - len(out)):
                if byte < limit:
                    append(population[byte % n])
                    if len(out) == k:
                        break
        return out

    def seed(self, *args, **kwargs):
        """No-op: entropy-based, so there is no seed state to set."""

    def _notimplemented(self, *args, **kwargs):
        raise NotImplementedError("BufferedSecureRandom is entropy-based; state cannot be saved or restored")

    getstate = setstate = _notimplemented


# Every live BufferedSecureRandom, so a forked child can wipe the buffers it
# inherited. Without this, parent and child would draw identical "random" bytes.
_buffered_instances = weakref.WeakSet()


def _reset_buffered_instances_after_fork():
    for rng in list(_buffered_instances):
        rng._reset_after_fork()


if hasattr(os, "register_at_fork"):  # POSIX only; there is no fork on Windows
    os.register_at_fork(after_in_child=_reset_buffered_instances_after_fork)


class StringGenerator:
    """Generate a randomized string of characters using a template.

    The purpose of this class is to generate a string of characters
    according to a template.  The template language is superficially
    similar to regular expressions but fundamentally different in
    purpose.

    Usage::

        StringGenerator(template).render()
        StringGenerator(template).render_set(10)

    The first produces one string; the second a set of 10 strings that
    are unique. For example::

        StringGenerator(r"[\\d]{10}").render_set(10)

    generates 10 unique strings of 10 digits each.

    """

    # Per-instance; assigned in __init__. Declared here only as a type hint so
    # it is never a shared class attribute (which would let one instance clobber
    # another's RNG and break seeded determinism / thread-safety).
    randomizer: typing.Optional[random.Random]

    # Exposed here so callers can opt into the fast secure RNG without a second
    # import: SG(pattern, randomizer=SG.BufferedSecureRandom()).
    BufferedSecureRandom = BufferedSecureRandom

    class SyntaxError(Exception):
        """Catch syntax errors."""

    class UniquenessError(Exception):
        """Catch when template can't generate required list count."""

    meta_chars = "[]{}()|&$"
    mytab = " " * 4

    string_code = {
        "d": string.digits,
        "w": "_" + string.ascii_letters + string.digits,
        "W": string.whitespace + string.punctuation,
        "s": string.whitespace,
        "p": string.punctuation,
        "l": string.ascii_letters,
        "u": string.ascii_uppercase,
        "U": string.ascii_uppercase,
        "c": string.ascii_lowercase,
        "o": string.octdigits,
        "h": string.hexdigits,
        "r": string.printable,
    }
    string_code_help = {
        "d": "digits",
        "w": "_ + ascii_letters + digits",
        "W": "whitespace + punctuation",
        "s": "whitespace",
        "p": "punctuation",
        "l": "ascii_letters",
        "u": "ascii_uppercase",
        "U": "ascii_uppercase",
        "c": "ascii_lowercase",
        "o": "octdigits",
        "h": "hexdigits",
        "r": "printable",
    }

    class StringNode(ABC):
        """The abstract class for all nodes"""

        @abstractmethod
        def render(self, randomizer, **kwargs):
            pass

        @abstractmethod
        def count(self, randomizer, **kwargs):
            pass

        @abstractmethod
        def dump(self):
            pass

    class Sequence:
        """Render a sequence of nodes from the template."""

        def __init__(self, seq):
            """seq is a list."""
            self.seq = seq  # list of StringNodes

        def render(self, randomizer, **kwargs):
            return "".join([x.render(randomizer, **kwargs) for x in self.seq])

        def count(self, randomizer, **kwargs):
            """This sequence of counts:
            P x P x P...
            The cummulative product.
            """
            d = [_.count(randomizer, **kwargs) for _ in self.seq]
            x = 1
            for i in d:
                x *= i
            return x

        def shuffle_options(self):
            """The ways this node can fill a '&', as lists of (chars, lo, hi).

            Inside a '&' order is lost, so a sequence contributes the entries of
            all its parts: one list per combination of its parts' options.
            """
            options = [[]]
            for node in self.seq:
                options = [mine + theirs for mine in options for theirs in node.shuffle_options()]
                if len(options) > SHUFFLE_COUNT_BUDGET:
                    raise NotImplementedError("count() for this '&' has too many '|' branch combinations")
            return options

        def dump(self, level=-1):
            print((StringGenerator.mytab * level) + f"{self.__class__.__name__}")
            for s in self.seq:
                s.dump(level + 1)

    class SequenceOR(Sequence):
        """Randomly choose from operands."""

        def render(self, randomizer, **kwargs):
            """Return on of a sequence of nodes."""

            return self.seq[randomizer.randint(0, len(self.seq) - 1)].render(randomizer, **kwargs)

        def count(self, randomizer, **kwargs):
            return sum([x.count(randomizer, **kwargs) for x in self.seq])

        def shuffle_options(self):
            """Any one branch's options: a string counts if some choice of branches can produce it."""
            return [option for node in self.seq for option in node.shuffle_options()]

        def dump(self, level=-1):
            print((StringGenerator.mytab * level) + repr(self))
            for s in self.seq:
                s.dump(level + 1)

        def __repr__(self):
            return f"{self.__class__.__name__}"

        def __str__(self):
            return "OR"

    class SequenceAND(Sequence):
        """Render a permutation without replacement
        of characters from operands.
        """

        def render(self, randomizer, **kwargs):
            """Return a permutation without replacement of all characters in seq."""
            char_list = list("".join([x.render(randomizer, **kwargs) for x in self.seq]))
            randomizer.shuffle(char_list)
            return "".join(char_list)

        def count(self, randomizer, **kwargs):
            """Number of distinct strings a permutation ('&') of the operands produces.

            '&' shuffles together the characters produced by all operands. When
            every operand is fixed the multiset of characters is known, and the
            answer is the number of distinct permutations of that multiset.

            Otherwise operands are flattened into (chars, lo, hi) entries and
            ``_count_shuffle`` counts every string whose characters can be
            shared out among them. Classes are taken as sets, so this counts
            distinct strings even for a class with repeats such as [aab]. See
            ``StringGenerator.count`` for the assumptions behind counting.
            """
            options = self.shuffle_options()
            if len(options) == 1 and all(lo == hi and (lo == 0 or len(set(c)) == 1) for c, lo, hi in options[0]):
                # Every operand is fixed, so the multiset of characters is known.
                return permutation_count("".join(c[0] * lo for c, lo, _ in options[0] if lo))
            return _count_shuffle(options)

        def dump(self, level=-1):
            print((StringGenerator.mytab * level) + repr(self))
            for s in self.seq:
                s.dump(level + 1)

        def __str__(self):
            return "AND"

        def __repr__(self):
            return f"{self.__class__.__name__}"

    class Literal(StringNode):
        """Render a literal string."""

        def __init__(self, chars):
            self.literal = chars  # a literal string

        def render(self, randomizer, **kwargs):
            return self.literal

        def count(self, randomizer, **kwargs):
            return 1

        def shuffle_options(self):
            return [[(c, 1, 1) for c in self.literal]]

        def dump(self, level=0):
            print((StringGenerator.mytab * level) + repr(self))

        def __str__(self):
            return self.literal

        def __repr__(self):
            return f"{self.__class__.__name__}: {self.literal}"

    class CharacterSet(StringNode):
        """Render a random combination from a set of characters."""

        def __init__(self, chars, start, cnt):
            self.chars = chars
            self.start = int(start)
            self.cnt = int(cnt)

        def render(self, randomizer, **kwargs):
            if self.start > -1:
                cnt = randomizer.randint(self.start, self.cnt)
            else:
                cnt = self.cnt

            # choices() draws all cnt characters in a single C-level call, far
            # faster than one randint() per character for large outputs.
            return "".join(randomizer.choices(self.chars, k=cnt))

        def count(self, randomizer, **kwargs):
            """Permutation with replacement.
            The cummulative sum of c ** r
            """
            if self.start < 0:
                # fixed length
                return len(self.chars) ** self.cnt
            # range
            return sum([len(self.chars) ** r for r in range(self.start, self.cnt + 1)])

        def shuffle_options(self):
            lo = self.cnt if self.start < 0 else self.start
            return [[(self.chars, lo, self.cnt)]]

        def dump(self, level=0):
            print(StringGenerator.mytab * level + repr(self))

        def __str__(self):
            return f"start={self.start}, cnt={self.cnt}, chars={self.chars}"

        def __repr__(self):
            return f"{self.__class__.__name__}: start={self.start}, cnt={self.cnt}, chars={self.chars}"

    class Source(StringNode):
        """Render a string from a generator, list, function."""

        def __init__(self, source):
            self.source = source

        def render(self, randomizer, **kwargs):
            src = kwargs.get(self.source, "")
            if isinstance(src, (list, tuple)):
                return str(randomizer.choice(src))
            if isinstance(src, (set, frozenset)):
                # choice() needs indexing. Sort when possible so a seeded
                # generator stays deterministic regardless of hash ordering.
                try:
                    members = sorted(src)
                except TypeError:
                    members = list(src)
                return str(randomizer.choice(members))
            if callable(src):
                return str(src())
            if isinstance(src, (types.GeneratorType, collections.abc.Iterator)):
                return str(next(src))
            return str(src)

        def count(self, randomizer, **kwargs):
            """Since a source name can be a callable, we can't say what the count
            is.

            """
            raise NotImplementedError("Cannot get count for source nodes")

        def shuffle_options(self):
            raise NotImplementedError("Cannot get count for source nodes")

        def dump(self, level=0):
            print((StringGenerator.mytab * level) + "$%s" % self.source)

        def __repr__(self):
            return f"{self.__class__.__name__}: {self.source}"

        def __str__(self):
            return "${%s}" % self.source

    def __init__(self, pattern, uaf=10, randomizer=None, seed=None):
        self.pattern = pattern
        self.pos = 0
        self.unique_attempts_factor = uaf
        self.tokens = self._tokenize()
        self.seq = self._parse()
        if randomizer:
            if not (
                hasattr(randomizer, "randint")
                and hasattr(randomizer, "choice")
                and hasattr(randomizer, "choices")
                and hasattr(randomizer, "shuffle")
            ):
                raise TypeError(
                    "The randomizer class instance must provide at least these methods: "
                    "randint, choice, choices, shuffle"
                )
            self.randomizer = randomizer
        else:
            self.randomizer = randomizer_factory(seed)

    def getCharacterRange(self, f, t):
        # support z-a as a range
        if not ord(f) < ord(t):
            f, t = t, f
        if (ord(t) - ord(f)) > 10000:  # protect against large sets ?
            raise StringGenerator.SyntaxError("character range too large: %s - %s: %s" % (f, t, ord(t) - ord(f)))
        return "".join(map(chr, range(ord(f), ord(t) + 1)))

    # ----- Tokenizer ------------------------------------------------------

    # Structural metacharacters each map to their own token type. Everything
    # else becomes a CHAR token. Crucially, a backslash escape is resolved
    # exactly once here into a CHAR token (escaped=True), so the parser never
    # sees a backslash and never has to guess whether a metacharacter was
    # escaped via lookbehind.
    _meta_token = {
        "[": "LBRACKET",
        "]": "RBRACKET",
        "{": "LBRACE",
        "}": "RBRACE",
        "(": "LPAREN",
        ")": "RPAREN",
        "|": "PIPE",
        "&": "AMP",
        "$": "DOLLAR",
    }

    def _tokenize(self):
        """Turn self.pattern into a flat list of tokens ending in EOF."""
        tokens = []
        pattern = self.pattern
        i = 0
        n = len(pattern)
        while i < n:
            ch = pattern[i]
            if ch == "\\":
                if i + 1 < n:
                    tokens.append(Token("CHAR", pattern[i + 1], True))
                    i += 2
                else:
                    # A trailing backslash escapes nothing; drop it.
                    i += 1
                continue
            kind = self._meta_token.get(ch)
            if kind:
                tokens.append(Token(kind, ch))
            else:
                tokens.append(Token("CHAR", ch))
            i += 1
        tokens.append(Token("EOF", None))
        return tokens

    # ----- Parser ---------------------------------------------------------

    def _peek(self):
        return self.tokens[self.pos]

    def _advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _parse(self):
        self.pos = 0
        return self._parse_sequence(level=0)

    def _parse_literal(self):
        """Consume a run of CHAR tokens into a single Literal node."""
        chars = []
        while self._peek().type == "CHAR":
            chars.append(self._advance().value)
        return StringGenerator.Literal("".join(chars))

    def _parse_source(self):
        """Parse a ${identifier} source; '$' and '{' are the current tokens."""
        self._advance()  # $
        self._advance()  # {
        chars = []
        while True:
            tok = self._advance()
            if tok.type == "EOF":
                raise StringGenerator.SyntaxError("unexpected end of input getting source")
            if tok.type == "RBRACE":
                break
            chars.append(tok.value if tok.value is not None else "")
        identifier = "".join(chars)
        if not identifier or not identifier.isidentifier():
            raise StringGenerator.SyntaxError("not a valid identifier: %s" % identifier)
        return StringGenerator.Source(identifier)

    def _parse_quantifier(self):
        """Parse a {m}, {m:n} or {m-n} quantifier; '{' is the current token."""
        self._advance()  # {
        start = -1
        digits = "0"
        prev_was_separator = False
        while True:
            tok = self._advance()
            if tok.type == "EOF":
                raise StringGenerator.SyntaxError("unexpected end of input getting quantifier")
            if tok.type == "RBRACE":
                if prev_was_separator:
                    # the user likely expected python slice notation, where the
                    # upper bound may be left open; we require a closed range
                    raise StringGenerator.SyntaxError("quantifier range must be closed")
                break
            if tok.type == "CHAR" and tok.value in ":-":
                start = int(digits)
                digits = "0"
                prev_was_separator = True
                continue
            # ASCII digits only: str.isnumeric() also accepts '²', '½', etc.,
            # which int() then rejects with a raw ValueError
            if tok.type == "CHAR" and tok.value in string.digits:
                digits += tok.value
                prev_was_separator = False
                continue
            raise StringGenerator.SyntaxError("non-digit in count")
        end = int(digits)
        if start > end:
            # caught here rather than as a ValueError from randint() on every render
            raise StringGenerator.SyntaxError("quantifier range is reversed: {%d:%d}" % (start, end))
        return [start, end]

    def _parse_character_class(self):
        """Parse a [...] class with individual members, ranges and shortcuts.

        The current token is the opening '['.
        """
        self._advance()  # [
        chars = []
        closed = False
        while True:
            tok = self._peek()
            if tok.type == "EOF":
                # Unterminated class. The original parser tolerated this, so we
                # keep that behavior rather than introduce a new error here.
                break
            if tok.type == "RBRACKET":
                self._advance()
                closed = True
                break
            if tok.type != "CHAR":
                raise StringGenerator.SyntaxError("Un-escaped character in class definition: %s" % tok.value)

            nxt = self.tokens[self.pos + 1]
            if not tok.escaped and nxt.type == "CHAR" and not nxt.escaped and nxt.value == "-":
                # a range: <near> '-' <far>
                near = self._advance().value
                self._advance()  # hyphen
                far = self._advance()
                if far.type != "CHAR":
                    raise StringGenerator.SyntaxError("unexpected end of class range")
                chars.append(self.getCharacterRange(near, far.value))
                continue

            if tok.escaped and tok.value in self.string_code:
                chars.append(self.string_code[tok.value])
            else:
                chars.append(tok.value)
            self._advance()

        text = "".join(chars)
        if not text:
            raise StringGenerator.SyntaxError("empty character class")

        if closed and self._peek().type == "LBRACE":
            start, cnt = self._parse_quantifier()
        elif closed:
            start, cnt = -1, 1
        else:
            # unterminated class: original left start=0 (renders 0 or 1 char)
            start, cnt = 0, 1
        return StringGenerator.CharacterSet(text, start, cnt)

    def _parse_sequence(self, level=0):
        """Parse a sequence of nodes, honoring the '|' and '&' operators.

        The operator handling mirrors the original parser: operands are
        gathered onto a stack and committed into a SequenceOR/SequenceAND
        whenever the operator changes or a new operand group begins.
        """
        operand_stack = []
        op = None
        seq = []

        def commit_operands():
            nonlocal operand_stack, op, seq
            if op and operand_stack:
                klass = StringGenerator.SequenceOR if op == "|" else StringGenerator.SequenceAND
                seq.append(klass(operand_stack[:]))
                operand_stack = []
                op = None

        # Track whether the previously consumed token was a binary operator so
        # we can tell if a new '[', '(' or '${' opens a fresh operand group.
        prev_exists = False
        prev_is_operator = False
        sequence_closed = False

        while True:
            tok = self._peek()
            t = tok.type

            if t == "EOF":
                break
            elif t == "CHAR":
                seq.append(self._parse_literal())
                prev_exists, prev_is_operator = True, False
            elif t == "DOLLAR" and self.tokens[self.pos + 1].type == "LBRACE":
                if prev_exists and not prev_is_operator:
                    commit_operands()
                seq.append(self._parse_source())
                prev_exists, prev_is_operator = True, False
            elif t == "LBRACKET":
                if prev_exists and not prev_is_operator:
                    commit_operands()
                seq.append(self._parse_character_class())
                prev_exists, prev_is_operator = True, False
            elif t == "LPAREN":
                if prev_exists and not prev_is_operator:
                    commit_operands()
                self._advance()  # (
                seq.append(self._parse_sequence(level + 1))
                prev_exists, prev_is_operator = True, False
            elif t == "RPAREN":
                if level == 0:
                    raise StringGenerator.SyntaxError("Extra closing parenthesis")
                self._advance()  # )
                sequence_closed = True
                break
            elif t in ("PIPE", "AMP"):
                if op and not op == tok.value:
                    # operator switched; flush the pending operand group
                    commit_operands()
                op = tok.value
                self._advance()
                prev_exists, prev_is_operator = True, True
            else:
                # LBRACE, RBRACE, or a '$' not introducing a source.
                raise StringGenerator.SyntaxError("Un-escaped special character: %s" % tok.value)

            if op and len(seq):
                operand_stack.append(seq.pop())

        commit_operands()

        if level > 0 and not sequence_closed:
            # finishing a nested sequence without a closing parenthesis
            raise StringGenerator.SyntaxError("Missing closing parenthesis")

        return StringGenerator.Sequence(seq)

    def render(self, **kwargs) -> str:
        """Produce a randomized string that fits the template/pattern.

        Args:
            **kwargs: values for ``${name}`` sources in the template.

        Returns:
            The generated string.

        """
        return self.seq.render(self.randomizer, **kwargs)

    def count(self, **kwargs) -> int:
        r"""Return the size of the generation sample space for the template.

        This is the number of distinct strings the template can produce, but
        only under the following assumptions. Where they do not hold, the value
        is the size of the *generation* space (the number of ways the template
        can be filled in), which may exceed the number of distinct strings:

        * **Character classes contain no duplicate characters.** ``len(chars)``
          is used as the alphabet size, so a class with repeats (e.g.
          ``[a\d\d]``) counts each repeat as a separate option and overcounts.
          The generator also weights repeated characters more heavily when
          rendering, so this number reflects that weighting.
        * **Alternation branches are disjoint** (``|``). The count sums the
          branch sizes, which equals the number of distinct results only if no
          two branches can produce the same string; overlapping branches
          overcount.
        * **Variable-length parts of a sequence do not produce the same string
          in more than one way.** The count multiplies the sizes of the parts,
          so ``[a]{0:1}[a]{0:1}`` counts 4 (``""``, ``"a"`` twice, ``"aa"``)
          although only 3 distinct strings exist.

        The permutation operator (``&``) is the exception: its operands are
        shuffled together, so it is counted directly as the number of
        *distinct* strings it can produce. Inside a ``&`` none of the
        assumptions above are needed: each class is taken as a set (``[aab]``
        counts as ``[ab]``), a string counts once however many ways the
        operands or ``|`` branches could produce it, and nested sequences and
        ``&`` simply contribute their characters. This differs from the
        generation space for a class with repeats: ``[aab]&c`` counts 4
        (``ac``, ``ca``, ``bc``, ``cb``), where the generation space is 6 (3
        ways to fill the class, times 2 orders).
        Counting ``&`` over operands that can vary takes work that grows with
        the number of operands and the length ranges; past
        ``strgen.SHUFFLE_COUNT_BUDGET`` it raises NotImplementedError.

        ``count()`` also raises NotImplementedError if the template contains a
        ``${...}`` source, since a source may be an arbitrary callable or list
        whose size is unknown.
        """
        return self.seq.count(self.randomizer, **kwargs)

    def dump(self, cnt=None, **kwargs):
        """Print the parse tree and then call render for an example."""
        import sys

        print("StringGenerator version: %s" % (__version__))
        print("Python version: %s" % sys.version)
        print(f"Random method provider class: {self.randomizer.__class__.__name__}")
        self.seq.dump()
        try:
            outcome_count = self.count(**kwargs)
        except NotImplementedError:
            # sources have no well-defined count, and a large '&' is over budget
            outcome_count = "n/a"
        print(f"Potential outcome count: {outcome_count}")
        print("Example result:")
        if cnt:
            return self.render_list(cnt, **kwargs)
        return self.render(**kwargs)

    def render_list(self, cnt, unique=False, progress_callback=None, **kwargs) -> typing.List:
        """Return a list of generated strings.

        Args:
            cnt (int): length of list
            unique (bool): whether to make entries unique
            progress_callback: callable

        Returns:
            list.

        We keep track of total attempts because a template may
        specify something impossible to attain, like [1-9]{} with cnt==1000

        """

        rendered_list = []
        seen = set()  # O(1) membership; rendered_list keeps the order
        i = 0
        total_attempts = 0
        while True:
            if i >= cnt:
                break
            if total_attempts > cnt * self.unique_attempts_factor:
                raise StringGenerator.UniquenessError("couldn't satisfy uniqueness")
            s = self.render(**kwargs)
            if unique:
                if s not in seen:
                    seen.add(s)
                    rendered_list.append(s)
                    i += 1
            else:
                rendered_list.append(s)
                i += 1
            total_attempts += 1

            # Optionally trigger the progress indicator to inform others about our progress
            if progress_callback and callable(progress_callback):
                progress_callback(i, cnt)

        return rendered_list

    def render_set(self, cnt, **kwargs) -> typing.Set:
        """Return a set of generated strings that will as a result be unique.

        Args:
            cnt (int): length of list

        Returns:
            set

        This is like ``render_list(n, unique=True)`` but does not take a
        progress callback and returns a set.

        Feasibility is not checked up front (``count()`` can be slow on large
        ranges). Instead, if ``unique_attempts_factor * max(cnt, 1000)`` draws
        in a row add no new string, the template is taken to be unable to
        produce ``cnt`` distinct strings and UniquenessError is raised. So this
        raises rather than looping forever::

            SG("[123]{2}").render_set(100)

        """

        results: typing.Set = set()
        # Stalls are measured in draws, not rounds: each round only draws the
        # shortfall, so near the end a round is a single draw and a handful of
        # empty rounds is normal even for feasible templates. The floor of 1000
        # keeps small requests that need every possible output from failing
        # while the last few rare strings are still being found.
        stall_limit = self.unique_attempts_factor * max(cnt, 1000)
        stalled = 0
        while len(results) < cnt:
            before = len(results)
            batch = cnt - before
            results |= {self.render(**kwargs) for _ in range(batch)}
            if len(results) > before:
                stalled = 0
            else:
                stalled += batch
                if stalled >= stall_limit:
                    raise StringGenerator.UniquenessError(
                        "couldn't satisfy uniqueness: %d draws in a row added no new string "
                        "(have %d of %d)" % (stalled, before, cnt)
                    )

        return results

    def __str__(self):
        return self.render()

    def __repr__(self):
        return f"{self.__class__.__name__}, {self.pattern}, {self.randomizer.__class__.__name__}"
