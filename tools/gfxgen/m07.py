"""The robot contest banner and the professor's caption, laid out once and placed in each of the four pictures."""
import math

AWARD_ANGLE, CARD_ANGLE = 10, 19


def turned(origin, angle, scale):
    ox, oy = origin
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda dx, dy: (ox + scale * (dx * c - dy * s), oy + scale * (dx * s + dy * c))


def award(erase, slant, path, image, origin, k):
    """origin: the middle of the '44th ... contest' block; k: size against m07a_6000_c15."""
    at = turned(origin, AWARD_ANGLE, k)
    for a, b, half in (((-164, 1), (168, 0), 21),((-177, 37), (-90, 37), 17), ((-69, 39), (172, 39), 18),
                       ((-101, 68), (100, 68), 12)):
        erase(path, image, at(*a), at(*b), half * k)

    def text(dx, dy, wide, high, size, low, style, words):
        slant(path, image, at(dx, dy), round(wide * k), max(round(high * k), 11), AWARD_ANGLE,
              f'font=sans-x size={max(round(size * k), 8)} min={max(round(low * k), 6)} {style}', words)

    edge = max(round(2 * k), 1)
    text(0, -9, 300, 20, 16, 12, 'fill=101418', '44th Idea Showdown')
    text(0, 9, 300, 20, 16, 12, 'fill=101418', 'Tech College Robot Contest 2031')
    text(-133, 37, 96, 34, 22, 15, f'fill=f4f43c stroke={edge}:5a6420', 'WINNER')
    text(50, 39, 236, 36, 27, 18, f'fill=50f4e4 stroke={edge}:14605c', 'Midorigaoka High A')
    text(-1, 69, 200, 23, 15, 11, 'fill=60f4e0 stroke=1:14605c', '(Special Regular-School Entry)')


def card(plate, slant, path, image, origin, k):
    """origin: left end of the middle of the small first line; k: size against m07a_6000_c7."""
    at = turned(origin, CARD_ANGLE, k)
    plate(path, image, at(-6, 0), at(250, 0), 12 * k, (0, 0, 0))
    plate(path, image, at(-8, 31), at(256, 31), 19 * k, (0, 0, 0))
    slant(path, image, at(116, 0), round(236 * k), max(round(20 * k), 11), CARD_ANGLE,
          f'font=sans-b size={max(round(16 * k), 8)} min={max(round(11 * k), 6)} fill=ffffff', 'CERN Full Professor')
    slant(path, image, at(76, 31), round(164 * k), max(round(32 * k), 16), CARD_ANGLE,
          f'font=serif size={max(round(25 * k), 11)} min={max(round(17 * k), 8)} fill=ffffff', 'Yuri Fukase')


def draw(erase, plate, slant):
    for image in ('000', '001'):
        base = 'sep/M07/psp/telop/m07a_6000_'
        award(erase, slant, base + 'c15.xa', image, (235, 148), 1.0)
        award(erase, slant, base + 'c10.xa', image, (221, 140), 0.93)
        award(erase, slant, base + 'c5.xa', image, (117, 73.5), 0.49)
        card(plate, slant, base + 'c7.xa', image, (47, 187), 1.0)
        card(plate, slant, base + 'c10.xa', image, (45, 432), 0.94)
        card(plate, slant, base + 'c5.xa', image, (24, 229), 0.51)
