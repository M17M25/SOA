package com.medibook.util;

import java.time.LocalDate;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.Locale;

/** Display helpers that accept both the spec formats and the current raw Flask output. */
public final class Fmt {
    private Fmt() {}

    /** "2026-12-27" stays; "Sun, 27 Dec 2026 00:00:00 GMT" becomes "2026-12-27". */
    public static String date(String raw) {
        if (raw == null) return "";
        String s = raw.trim();
        try {
            return LocalDate.parse(s).toString();
        } catch (DateTimeParseException ignored) { }
        try {
            return ZonedDateTime.parse(s, DateTimeFormatter.RFC_1123_DATE_TIME).toLocalDate().toString();
        } catch (DateTimeParseException ignored) { }
        return s;
    }

    /** "10:00:00" becomes "10:00"; "10:00" stays. */
    public static String time(String raw) {
        if (raw == null) return "";
        String s = raw.trim();
        return s.length() >= 5 ? s.substring(0, 5) : s;
    }

    public static String money(double v) {
        return String.format(Locale.US, "%.2f EGP", v);
    }
}
