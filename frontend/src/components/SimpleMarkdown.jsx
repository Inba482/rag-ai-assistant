function renderInline(text) {
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={i}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-100 text-slate-800 font-mono text-xs border border-slate-200"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={i} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
}

function parseTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableSeparator(line) {
  return /^\|?(\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?$/.test(line.trim());
}

function SimpleMarkdown({ content }) {
  if (!content) return null;

  const blocks = content.split(/(```[\s\S]*?```)/g);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-[#1E293B] break-words">
      {blocks.map((block, bIdx) => {
        if (block.startsWith("```") && block.endsWith("```")) {
          const code = block.replace(/^```[^\n]*\n?/, "").replace(/```$/, "");
          return (
            <pre
              key={bIdx}
              className="p-3 rounded-lg bg-slate-900 text-slate-100 font-mono text-xs overflow-x-auto"
            >
              <code>{code}</code>
            </pre>
          );
        }

        const lines = block.split("\n");
        const elements = [];
        let listItems = [];
        let listType = null;

        const flushList = (keyPrefix) => {
          if (listItems.length === 0) return;
          if (listType === "ol") {
            elements.push(
              <ol key={`${keyPrefix}-ol`} className="list-decimal list-inside space-y-1 pl-1">
                {listItems.map((item, idx) => (
                  <li key={idx}>{renderInline(item)}</li>
                ))}
              </ol>
            );
          } else {
            elements.push(
              <ul key={`${keyPrefix}-ul`} className="list-disc list-inside space-y-1 pl-1">
                {listItems.map((item, idx) => (
                  <li key={idx}>{renderInline(item)}</li>
                ))}
              </ul>
            );
          }
          listItems = [];
          listType = null;
        };

        for (let i = 0; i < lines.length; i++) {
          const trimmed = lines[i].trim();

          // Check for Markdown table (header + separator)
          if (
            trimmed.includes("|") &&
            i + 1 < lines.length &&
            isTableSeparator(lines[i + 1])
          ) {
            flushList(`${bIdx}-${i}`);
            const headers = parseTableRow(trimmed);
            i += 2; // skip header and separator
            const rows = [];
            while (i < lines.length && lines[i].trim().includes("|")) {
              rows.push(parseTableRow(lines[i]));
              i++;
            }
            i -= 1; // adjust for loop increment

            elements.push(
              <div
                key={`${bIdx}-tbl-${i}`}
                className="overflow-x-auto my-2 rounded-lg border border-[#E2E8F0]"
              >
                <table className="min-w-full text-xs text-left border-collapse">
                  <thead className="bg-[#172554] text-white">
                    <tr>
                      {headers.map((h, hIdx) => (
                        <th
                          key={hIdx}
                          className="px-3 py-2 font-semibold border-b border-[#E2E8F0] whitespace-nowrap"
                        >
                          {renderInline(h)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0] bg-white">
                    {rows.map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-[#EFF6FF] transition-colors">
                        {headers.map((_, cIdx) => (
                          <td key={cIdx} className="px-3 py-2 text-[#1E293B] align-top">
                            {row[cIdx] ? renderInline(row[cIdx]) : "—"}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
            continue;
          }

          const ulMatch = trimmed.match(/^[-*]\s+(.*)$/);
          const olMatch = trimmed.match(/^\d+\.\s+(.*)$/);

          if (ulMatch) {
            if (listType === "ol") flushList(`${bIdx}-${i}`);
            listType = "ul";
            listItems.push(ulMatch[1]);
          } else if (olMatch) {
            if (listType === "ul") flushList(`${bIdx}-${i}`);
            listType = "ol";
            listItems.push(olMatch[1]);
          } else {
            flushList(`${bIdx}-${i}`);
            if (trimmed.startsWith("### ")) {
              elements.push(
                <h4 key={`${bIdx}-${i}`} className="font-semibold text-[#1E293B] mt-2">
                  {renderInline(trimmed.slice(4))}
                </h4>
              );
            } else if (trimmed.startsWith("## ")) {
              elements.push(
                <h3 key={`${bIdx}-${i}`} className="font-semibold text-base text-[#1E293B] mt-2">
                  {renderInline(trimmed.slice(3))}
                </h3>
              );
            } else if (trimmed) {
              elements.push(<p key={`${bIdx}-${i}`}>{renderInline(trimmed)}</p>);
            }
          }
        }

        flushList(`${bIdx}-end`);
        return <div key={bIdx} className="space-y-1.5">{elements}</div>;
      })}
    </div>
  );
}

export default SimpleMarkdown;
