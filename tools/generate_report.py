from pathlib import Path


def escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_object(lines):
    commands = ["BT", "/F1 12 Tf", "50 790 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append("0 -30 Td")
        commands.append(f"({escape(line)}) Tj")
    commands.append("ET")
    payload = "\n".join(commands).encode("latin-1", "replace")
    return b"<< /Length " + str(len(payload)).encode() + b" >>\nstream\n" + payload + b"\nendstream"


pages = [
    [
        "Linear probing hash table comparison",
        "Page 1 - implementation and experiment",
        "Separate chaining and linear probing share the Horner hash and mapping interface.",
        "Linear probing checks (home + 1) % capacity until empty or matched.",
        "Deletion uses tombstones so later probes remain correct.",
        "A full table rejects a new key and still allows updating an existing key.",
        "The experiment uses capacity 4093 and load factors 0.1 through 0.9.",
        "Both methods use the same random seed and the same inserted keys.",
        "Chaining success theory: 1 + alpha/2",
        "Chaining miss theory: alpha",
        "Linear success theory: (1 + 1/(1-alpha))/2",
        "Linear miss theory: (1 + 1/(1-alpha)^2)/2",
    ],
    [
        "Linear probing hash table comparison",
        "Page 2 - results",
        "Graph: experiments/probe_experiment.svg",
        "CSV: experiments/results.csv",
        "Low load factors show only small differences.",
        "Linear probing cost rises quickly as alpha approaches 1.",
        "Primary clustering extends collision neighborhoods.",
        "Separate chaining grows more gradually.",
        "At alpha=0.9 finite samples can differ from the textbook theory.",
        "Interpret measured points and theoretical curves together.",
        "Recommendation: resize near 0.75 and keep linear probing sparse.",
        "Select linear mode: URLShortener(table_type=\"linear\")",
        "or make serve TABLE=linear",
    ],
]

objects = [
    b"<< /Type /Catalog /Pages 2 0 R >>",
    b"<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 7 0 R >> >> /Contents 4 0 R >>",
    text_object(pages[0]),
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 7 0 R >> >> /Contents 6 0 R >>",
    text_object(pages[1]),
    b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
]

pdf = bytearray(b"%PDF-1.4\n")
offsets = [0]
for number, obj in enumerate(objects, 1):
    offsets.append(len(pdf))
    pdf.extend(f"{number} 0 obj\n".encode())
    pdf.extend(obj)
    pdf.extend(b"\nendobj\n")

xref = len(pdf)
pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
pdf.extend(b"0000000000 65535 f \n")
for offset in offsets[1:]:
    pdf.extend(f"{offset:010d} 00000 n \n".encode())
pdf.extend(
    f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
    f"startxref\n{xref}\n%%EOF\n".encode()
)

path = Path("report.pdf")
path.write_bytes(pdf)
print(path)
