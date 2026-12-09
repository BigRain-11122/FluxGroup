// ============================================================================
// L4 ENGINE SEAT - PURE C# SUPPORT (2026-12-06, job 15 / W3)
// AUTHORITY: art-world-v1.json (camera block), ugc-package.schema.json,
//            placement.schema.json, D21.
// STATUS:    deterministic, engine-independent helpers only. No UnityEngine /
//            URP symbols are referenced. Engine availability of SHA-256 and of
//            any runtime JSON facility remains NOT ASSESSED (VERSION.md absent).
// SCOPE:     new .cs only; no .meta, no DECISIONS, no tools, no test edits.
// ============================================================================

using System;
using System.Collections.Generic;
using System.Text;

namespace Flux.Engine
{
    /// <summary>
    /// Canonical JSON writer/reader matching the Python generator used by
    /// art_world_check.py: json.dumps(..., ensure_ascii=False, sort_keys=True,
    /// separators=(",", ":")). Numbers are kept as their source literal; the
    /// camera digest therefore uses explicit pinned literals, never float formatting.
    /// </summary>
    public static class CanonicalJson
    {
        /// <summary>Quote + escape a string; non-ASCII stays raw UTF-8 (ensure_ascii=False).</summary>
        public static string Quote(string value)
        {
            if (value == null) return "null";
            var sb = new StringBuilder(value.Length + 2);
            sb.Append('"');
            for (int i = 0; i < value.Length; i++)
            {
                char c = value[i];
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                        break;
                }
            }
            sb.Append('"');
            return sb.ToString();
        }

        public static string Object(params string[] members)
        {
            return "{" + string.Join(",", members ?? new string[0]) + "}";
        }

        public static string Array(params string[] items)
        {
            return "[" + string.Join(",", items ?? new string[0]) + "]";
        }

        public static string Bool(bool value) { return value ? "true" : "false"; }

        /// <summary>Member helper: Quote(key) + ":" + value.</summary>
        public static string Member(string key, string value) { return Quote(key) + ":" + value; }

        /// <summary>
        /// Minimal RFC-8259 subset parser -> canonical text. Used to canonicalise
        /// params.values before hashing. Depth-limited; no engine JSON API assumed.
        /// </summary>
        public static bool TryCanonicalize(string json, out string canonical, out string error)
        {
            canonical = null;
            error = null;
            if (json == null) { error = "null json"; return false; }
            try
            {
                var p = new Parser(json);
                string value = p.ParseValue(0);
                p.SkipWhitespace();
                if (!p.AtEnd) { error = "trailing content at " + p.Position; return false; }
                canonical = value;
                return true;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }
        }

        private sealed class Parser
        {
            private readonly string text;
            private int pos;
            public bool AtEnd { get { return pos >= text.Length; } }
            public int Position { get { return pos; } }
            public Parser(string text) { this.text = text; }

            public void SkipWhitespace()
            {
                while (pos < text.Length)
                {
                    char c = text[pos];
                    if (c == ' ' || c == '\t' || c == '\r' || c == '\n') pos++;
                    else break;
                }
            }

            public string ParseValue(int depth)
            {
                if (depth > 64) throw new InvalidOperationException("depth limit");
                SkipWhitespace();
                if (AtEnd) throw new InvalidOperationException("unexpected end");
                char c = text[pos];
                if (c == '{') return ParseObject(depth + 1);
                if (c == '[') return ParseArray(depth + 1);
                if (c == '"') return ParseString();
                if (c == 't') { Expect("true"); return "true"; }
                if (c == 'f') { Expect("false"); return "false"; }
                if (c == 'n') { Expect("null"); return "null"; }
                return ParseNumber();
            }

            private string ParseObject(int depth)
            {
                pos++; // {
                var members = new List<string>();
                SkipWhitespace();
                if (!AtEnd && text[pos] == '}') { pos++; return Object(members.ToArray()); }
                while (true)
                {
                    SkipWhitespace();
                    if (AtEnd || text[pos] != '"') throw new InvalidOperationException("object key at " + pos);
                    string key = ParseString();
                    SkipWhitespace();
                    if (AtEnd || text[pos] != ':') throw new InvalidOperationException("colon at " + pos);
                    pos++;
                    string value = ParseValue(depth);
                    members.Add(Quote(key) + ":" + value);
                    SkipWhitespace();
                    if (AtEnd) throw new InvalidOperationException("unterminated object");
                    if (text[pos] == '}') { pos++; break; }
                    if (text[pos] != ',') throw new InvalidOperationException("comma at " + pos);
                    pos++;
                }
                members.Sort(StringComparer.Ordinal);
                return Object(members.ToArray());
            }

            private string ParseArray(int depth)
            {
                pos++; // [
                var items = new List<string>();
                SkipWhitespace();
                if (!AtEnd && text[pos] == ']') { pos++; return Array(items.ToArray()); }
                while (true)
                {
                    items.Add(ParseValue(depth));
                    SkipWhitespace();
                    if (AtEnd) throw new InvalidOperationException("unterminated array");
                    if (text[pos] == ']') { pos++; break; }
                    if (text[pos] != ',') throw new InvalidOperationException("comma at " + pos);
                    pos++;
                }
                return Array(items.ToArray());
            }

            private string ParseString()
            {
                pos++; // opening quote
                var sb = new StringBuilder();
                while (pos < text.Length)
                {
                    char c = text[pos++];
                    if (c == '"') return Quote(sb.ToString());
                    if (c != '\\') { sb.Append(c); continue; }
                    if (pos >= text.Length) throw new InvalidOperationException("bad escape");
                    char e = text[pos++];
                    switch (e)
                    {
                        case '"': sb.Append('"'); break;
                        case '\\': sb.Append('\\'); break;
                        case '/': sb.Append('/'); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        case 'n': sb.Append('\n'); break;
                        case 'r': sb.Append('\r'); break;
                        case 't': sb.Append('\t'); break;
                        case 'u':
                            if (pos + 4 > text.Length) throw new InvalidOperationException("bad unicode escape");
                            int code;
                            if (!int.TryParse(text.Substring(pos, 4), System.Globalization.NumberStyles.HexNumber,
                                    System.Globalization.CultureInfo.InvariantCulture, out code))
                                throw new InvalidOperationException("bad unicode escape");
                            pos += 4;
                            sb.Append((char)code);
                            break;
                        default: throw new InvalidOperationException("bad escape");
                    }
                }
                throw new InvalidOperationException("unterminated string");
            }

            private string ParseNumber()
            {
                int start = pos;
                if (pos < text.Length && (text[pos] == '-' || text[pos] == '+')) pos++;
                while (pos < text.Length)
                {
                    char c = text[pos];
                    if ((c >= '0' && c <= '9') || c == '.' || c == 'e' || c == 'E' || c == '+' || c == '-') pos++;
                    else break;
                }
                if (start == pos) throw new InvalidOperationException("number at " + pos);
                return text.Substring(start, pos - start);
            }

            private void Expect(string token)
            {
                if (pos + token.Length > text.Length || text.Substring(pos, token.Length) != token)
                    throw new InvalidOperationException("expected " + token);
                pos += token.Length;
            }
        }
    }

    /// <summary>SHA-256 hex wrapper. Availability in the pinned engine build is NOT ASSESSED.</summary>
    public static class Sha256Hex
    {
        public const string Prefix = "sha256:";

        public static bool TryHashUtf8(string text, out string digest, out string error)
        {
            digest = null;
            error = null;
            if (text == null) { error = "null text"; return false; }
            try
            {
                using (var sha = System.Security.Cryptography.SHA256.Create())
                {
                    byte[] bytes = Encoding.UTF8.GetBytes(text);
                    byte[] hash = sha.ComputeHash(bytes);
                    var sb = new StringBuilder(Prefix.Length + hash.Length * 2);
                    sb.Append(Prefix);
                    for (int i = 0; i < hash.Length; i++) sb.Append(hash[i].ToString("x2"));
                    digest = sb.ToString();
                    return true;
                }
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }
        }

        public static bool IsWellFormed(string digest)
        {
            if (digest == null || !digest.StartsWith(Prefix, StringComparison.Ordinal)) return false;
            string hex = digest.Substring(Prefix.Length);
            if (hex.Length != 64) return false;
            for (int i = 0; i < hex.Length; i++)
            {
                char c = hex[i];
                if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
            }
            return true;
        }
    }

    /// <summary>Floor division for integer-millimetre block keys (C# truncates toward zero).</summary>
    public static class MmMath
    {
        public static int FloorDiv(int value, int divisor)
        {
            if (divisor == 0) throw new ArgumentOutOfRangeException("divisor");
            int q = value / divisor;
            int r = value % divisor;
            if (r != 0 && ((r < 0) != (divisor < 0))) q--;
            return q;
        }

        /// <summary>Snap to a positive grid step; negative-direction rounding rule is pinned here.</summary>
        public static int SnapNearest(int valueMm, int stepMm)
        {
            if (stepMm <= 0) throw new ArgumentOutOfRangeException("stepMm");
            return FloorDiv(valueMm + stepMm / 2, stepMm) * stepMm;
        }
    }
}
