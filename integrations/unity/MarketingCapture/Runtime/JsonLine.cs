using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace GameMarketingKit.Capture
{
    /// <summary>
    /// Minimal dependency-free JSON object builder for one JSONL row. Values: string, bool, int, long, float,
    /// double, float[]/double[], JsonLine (nested object) or null.
    /// </summary>
    public sealed class JsonLine
    {
        private readonly List<KeyValuePair<string, object>> _fields = new List<KeyValuePair<string, object>>();

        public JsonLine Add(string key, object value)
        {
            _fields.Add(new KeyValuePair<string, object>(key, value));
            return this;
        }

        public override string ToString()
        {
            var sb = new StringBuilder(256);
            Write(sb, this);
            return sb.ToString();
        }

        private static void Write(StringBuilder sb, object value)
        {
            switch (value)
            {
                case null: sb.Append("null"); break;
                case JsonLine obj:
                    sb.Append('{');
                    for (int i = 0; i < obj._fields.Count; i++)
                    {
                        if (i > 0) sb.Append(',');
                        WriteString(sb, obj._fields[i].Key);
                        sb.Append(':');
                        Write(sb, obj._fields[i].Value);
                    }
                    sb.Append('}');
                    break;
                case string s: WriteString(sb, s); break;
                case bool b: sb.Append(b ? "true" : "false"); break;
                case int n: sb.Append(n.ToString(CultureInfo.InvariantCulture)); break;
                case long n: sb.Append(n.ToString(CultureInfo.InvariantCulture)); break;
                case float f: sb.Append(float.IsFinite(f) ? f.ToString("R", CultureInfo.InvariantCulture) : "null"); break;
                case double d: sb.Append(double.IsFinite(d) ? d.ToString("R", CultureInfo.InvariantCulture) : "null"); break;
                case float[] fa:
                    sb.Append('[');
                    for (int i = 0; i < fa.Length; i++) { if (i > 0) sb.Append(','); Write(sb, fa[i]); }
                    sb.Append(']');
                    break;
                case double[] da:
                    sb.Append('[');
                    for (int i = 0; i < da.Length; i++) { if (i > 0) sb.Append(','); Write(sb, da[i]); }
                    sb.Append(']');
                    break;
                case IEnumerable<JsonLine> list:
                    sb.Append('[');
                    bool first = true;
                    foreach (var item in list) { if (!first) sb.Append(','); first = false; Write(sb, item); }
                    sb.Append(']');
                    break;
                default: WriteString(sb, value.ToString()); break;
            }
        }

        private static void WriteString(StringBuilder sb, string s)
        {
            sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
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
        }
    }
}
