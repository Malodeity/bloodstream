// Unpacks a raw Snappy block. Input is not trusted: nothing outside src and dst is read or written.
//
// The fast loop is Google's `DecompressBranchless` from Snappy 1.2.2 (snappy.cc), rewritten from C++ in C, since
// Blood takes no C++ from packages it downloads. Copyright 2005 and onwards Google Inc., see COPYING. The rest was
// written for bloodstream.
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// All is read before any is written, so the two may overlap.
static inline void copy16(uint8_t *d, const uint8_t *s) { uint64_t x[2]; memcpy(x, s, 16); memcpy(d, x, 16); }
static inline void copy32(uint8_t *d, const uint8_t *s) { uint64_t x[4]; memcpy(x, s, 32); memcpy(d, x, 32); }

// 32 bytes, or 64 if len is more than that.
static inline void copy_up_to_64(uint8_t *d, const uint8_t *s, size_t len) {
    copy32(d, s);
    if (__builtin_expect(len > 32, 0)) copy32(d + 32, s + 32);
}

// For each tag, its length minus the part of the distance that's in the tag. The low byte is the length. Literals get
// a distance of 256, which they don't have, so that only copies that overlap give more than 0 once the rest of the
// distance is taken off. So do ODD ones: long literals and distances of four bytes.
#define ODD 0xff
#define E(t) (int16_t)(((t) & 3) == 3 ? ODD : ((t) & 3) == 2 ? ((t) >> 2) + 1 \
    : ((t) & 3) == 1 ? (((t) >> 2) & 7) + 4 - ((t) >> 5) * 256 : (t) < 240 ? ((t) >> 2) + 1 - 256 : ODD)
static const int16_t TABLE[256] = {
    E(0), E(1), E(2), E(3), E(4), E(5), E(6), E(7),
    E(8), E(9), E(10), E(11), E(12), E(13), E(14), E(15),
    E(16), E(17), E(18), E(19), E(20), E(21), E(22), E(23),
    E(24), E(25), E(26), E(27), E(28), E(29), E(30), E(31),
    E(32), E(33), E(34), E(35), E(36), E(37), E(38), E(39),
    E(40), E(41), E(42), E(43), E(44), E(45), E(46), E(47),
    E(48), E(49), E(50), E(51), E(52), E(53), E(54), E(55),
    E(56), E(57), E(58), E(59), E(60), E(61), E(62), E(63),
    E(64), E(65), E(66), E(67), E(68), E(69), E(70), E(71),
    E(72), E(73), E(74), E(75), E(76), E(77), E(78), E(79),
    E(80), E(81), E(82), E(83), E(84), E(85), E(86), E(87),
    E(88), E(89), E(90), E(91), E(92), E(93), E(94), E(95),
    E(96), E(97), E(98), E(99), E(100), E(101), E(102), E(103),
    E(104), E(105), E(106), E(107), E(108), E(109), E(110), E(111),
    E(112), E(113), E(114), E(115), E(116), E(117), E(118), E(119),
    E(120), E(121), E(122), E(123), E(124), E(125), E(126), E(127),
    E(128), E(129), E(130), E(131), E(132), E(133), E(134), E(135),
    E(136), E(137), E(138), E(139), E(140), E(141), E(142), E(143),
    E(144), E(145), E(146), E(147), E(148), E(149), E(150), E(151),
    E(152), E(153), E(154), E(155), E(156), E(157), E(158), E(159),
    E(160), E(161), E(162), E(163), E(164), E(165), E(166), E(167),
    E(168), E(169), E(170), E(171), E(172), E(173), E(174), E(175),
    E(176), E(177), E(178), E(179), E(180), E(181), E(182), E(183),
    E(184), E(185), E(186), E(187), E(188), E(189), E(190), E(191),
    E(192), E(193), E(194), E(195), E(196), E(197), E(198), E(199),
    E(200), E(201), E(202), E(203), E(204), E(205), E(206), E(207),
    E(208), E(209), E(210), E(211), E(212), E(213), E(214), E(215),
    E(216), E(217), E(218), E(219), E(220), E(221), E(222), E(223),
    E(224), E(225), E(226), E(227), E(228), E(229), E(230), E(231),
    E(232), E(233), E(234), E(235), E(236), E(237), E(238), E(239),
    E(240), E(241), E(242), E(243), E(244), E(245), E(246), E(247),
    E(248), E(249), E(250), E(251), E(252), E(253), E(254), E(255),
};

// How far the fast loop stays from the ends of src and dst. It handles two tags at a time, each with up to 64 bytes.
#define SLACK 192

// Handles tags from *in and *out on until something odd comes up or an end is near.
static void unsnap_fast(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_len, size_t *in, size_t *out) {
    if (src_len - *in < SLACK || dst_len - *out < SLACK) return;
    const uint8_t *ip = src + *in, *const ip_max = src + src_len - SLACK;
    const ptrdiff_t at_max = (ptrdiff_t)(dst_len - SLACK);
    ptrdiff_t at = (ptrdiff_t)*out;
    // Every copy waits until the next tag is known, so that the processor needn't wait for it.
    uint8_t nothing[64] = {0};
    const uint8_t *from = nothing;
    size_t due = 0, tag = *ip++;
    do {
        for (int i = 0; i < 2; i++) {
            const uint8_t *const was = ip;
            const ptrdiff_t entry = TABLE[tag];
            const size_t kind = tag & 3;
#if defined(__x86_64__) || defined(_M_X64)
            // Loading both and then picking one is quicker here. `volatile` keeps the compiler from undoing that.
            const size_t skip = tag >> 2;
            const size_t if_literal = ((const volatile uint8_t *)ip)[1 + skip], if_copy = ((const volatile uint8_t *)ip)[kind];
            tag = kind == 0 ? if_literal : if_copy;
            ip = kind == 0 ? ip + 2 + skip : ip + 1 + kind;
#else
            if (kind == 0) {
                const size_t len = (tag >> 2) + 1;
                tag = ip[len];
                ip += len + 1;
            } else {
                tag = ip[kind];
                ip += kind + 1;
            }
#endif
            const uint32_t next = was[0] | (uint32_t)was[1] << 8;
            const ptrdiff_t rest = next & (uint32_t)(0x0000ffff00ff0000ull >> (kind * 16) & 0xffff);
            const size_t len = entry & 0xff;
            const ptrdiff_t start = at + (ptrdiff_t)due + entry - rest - (ptrdiff_t)len;
            if (__builtin_expect(entry > rest, 0)) {
                const size_t back = len - (size_t)(entry - rest);
                if ((len & 0x80) || start < 0 || back == 0) {
                    ip = was;
                    goto done;
                }
                copy_up_to_64(dst + at, from, due);
                at += (ptrdiff_t)due;
                from = nothing;
                due = 0;
                // The last few bytes over and over. Once 16 are there, copy from a whole number of repeats back.
                uint8_t *const d = dst + at;
                const uint8_t *const s = d - back;
                size_t far = back;
                if (back < 16) {
                    for (int k = 0; k < 16; k++) d[k] = s[k];
                    far = back * (16 / back + 1);
                } else {
                    copy16(d, s);
                }
                for (int k = 16; k < 64; k += 16) copy16(d + k, d - far + k);
                at += (ptrdiff_t)len;
                continue;
            }
            if (__builtin_expect(start < 0, 0) && kind != 0) {
                ip = was;
                goto done;
            }
            copy_up_to_64(dst + at, from, due);
            at += (ptrdiff_t)due;
            from = kind == 0 ? was : dst + start;
            due = len;
        }
    } while (ip < ip_max && at + (ptrdiff_t)due < at_max);
done:
    if (due > 0) copy_up_to_64(dst + at, from, due);
    *in = (size_t)(ip - 1 - src);
    *out = (size_t)at + due;
}

// How many bytes after a tag say how far back to copy from.
static const uint8_t EXTRA[4] = {0, 1, 2, 4};

// 1 if src holds exactly dst_len bytes once unpacked, which are then in dst. Otherwise 0, with anything in dst.
int32_t bloodstream_unsnap(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_len) {
    size_t in = 0, out = 0;
    uint64_t want = 0;
    for (int shift = 0;; shift += 7) {
        if (in == src_len || shift > 28) return 0;
        const uint8_t b = src[in++];
        want |= (uint64_t)(b & 127) << shift;
        if (b < 128) break;
    }
    if (want != dst_len) return 0;
    while (in < src_len) {
        unsnap_fast(src, src_len, dst, dst_len, &in, &out);
        // Then one tag with care.
        const uint32_t tag = src[in++], kind = tag & 3;
        const uint8_t *const ip = src + in;
        const size_t left = src_len - in, room = dst_len - out;
        size_t len = (tag >> 2) + 1, extra = EXTRA[kind];
        if (kind == 0) {
            if (len > 60) {
                extra = len - 60;
                if (left < extra) return 0;
                uint32_t n = 0;
                for (size_t i = 0; i < extra; i++) n |= (uint32_t)ip[i] << (8 * i);
                len = (size_t)n + 1;
            }
            if (len > left - extra || len > room) return 0;
            memcpy(dst + out, ip + extra, len);
            in += len;
        } else {
            if (left < extra) return 0;
            size_t back = 0;
            for (size_t i = 0; i < extra; i++) back |= (size_t)ip[i] << (8 * i);
            if (kind == 1) {
                len = ((tag >> 2) & 7) + 4;
                back |= tag >> 5 << 8;
            }
            if (back == 0 || back > out || len > room) return 0;
            for (size_t i = 0; i < len; i++) dst[out + i] = dst[out - back + i];
        }
        in += extra;
        out += len;
    }
    return out == dst_len;
}
