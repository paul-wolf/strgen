# Recipes

These examples use seeds so you can reproduce the output exactly. Drop the seed
for fresh results each time.

## Produce collisions

A quick check of whether two random sets overlap:

```pycon
>>> SG(r"[\u\d]{5}", seed=1).render_set(10000) & SG(r"[\u\d]{5}", seed=2).render_set(10000)
{'JA87D', 'UGVR1', 'FEEZ8'}
```

Three strings appear in both sets. Larger sets with the same pattern overlap
more:

```pycon
>>> len(SG(r"[\u\d]{5}", seed=1).render_set(100000) & SG(r"[\u\d]{5}", seed=2).render_set(100000))
187
```

Longer strings make an overlap very unlikely:

```pycon
>>> len(SG(r"[\u\d]{50}", seed=1).render_set(100000) & SG(r"[\u\d]{50}", seed=2).render_set(100000))
0
```

`count()` shows why. The number of possible results is:

```pycon
>>> SG(r"[\u\d]{5}").count()
60466176
>>> SG(r"[\u\d]{50}").count()
653318623500070906096690267158057820537143710472954871543071966369497141477376
```

The class `[\u\d]` has 36 characters (`A-Z` and `0-9`), so there are 36⁵ =
60,466,176 five-character strings, and 36⁵⁰ fifty-character ones.

## Coin flip

Flip a coin 10,000 times and count heads and tails:

```pycon
>>> import collections
>>> collections.Counter(SG("heads|tails", seed=1).render_list(10000))
Counter({'heads': 5055, 'tails': 4945})
```

Flip two coins 100 times and see how the combinations were distributed:

```pycon
>>> collections.Counter(zip(SG("heads|tails", seed=1).render_list(100), SG("heads|tails", seed=2).render_list(100)))
Counter({('tails', 'heads'): 27, ('tails', 'tails'): 27, ('heads', 'heads'): 23, ('heads', 'tails'): 23})
```

## Roll two dice

Roll two dice 1,000 times:

```pycon
>>> d = list(zip(SG(r"[123456]", seed=1).render_list(1000), SG(r"[123456]", seed=2).render_list(1000)))
>>> c = collections.Counter(d)
>>> len(c), c.most_common(3)
(36, [(('6', '3'), 38), (('4', '6'), 35), (('5', '1'), 34)])
```

Order matters here, so there are 36 possible outcomes, each expected about
1000 / 36 ≈ 28 times.

## Pick a card from a deck

First, some definitions:

```python
SPADE = "♠"
HEART = "♥"
DIAMOND = "♦"
CLUB = "♣"


def is_face_card(s):
    return s[0] in "JQK"


def is_black_suit(s):
    return s[-1] in (SPADE, CLUB)
```

Now pick a card at random 1,000 times. The suit class after `10` starts a new
element, so every rank gets a suit (see [Syntactical details](syntax.md)):

```pycon
>>> d = SG(f"J|Q|K|A|2|3|4|5|6|7|8|9|10[{HEART}{SPADE}{DIAMOND}{CLUB}]", seed=1).render_list(1000)
>>> collections.Counter(is_face_card(x) and is_black_suit(x) for x in d)
Counter({False: 893, True: 107})
```

There are 6 black face cards in 52, so we expect about 11.5%. We got 10.7%.

## Averages tend to a normal distribution

Pick a digit 100 times and take the mean, and do that 1,000 times. By the
central limit theorem, the means are approximately normally distributed around
4.5, the mean of the digits 0 to 9:

```pycon
>>> import statistics
>>> g = SG("0|1|2|3|4|5|6|7|8|9", seed=1)
>>> d = [statistics.mean(int(g.render()) for _ in range(100)) for _ in range(1000)]
>>> nd = statistics.NormalDist.from_samples(d)
>>> nd.mean, nd.stdev
(4.50685, 0.28631163415385663)
```

The expected standard deviation is √(8.25 / 100) ≈ 0.287, where 8.25 is the
variance of a single digit.
