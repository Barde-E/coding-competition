// Colore le code Python des blocs <pre><code> (mots-clés, textes, commentaires, nombres).
// Rien à faire : écrivez le code normalement dans enonce.html.
(function () {
  const KEYWORDS = new Set(["def", "return", "if", "elif", "else", "for", "while", "in", "and", "or", "not",
                            "import", "from", "pass", "break", "continue", "lambda", "len", "sum", "range"]);
  const VALUES = new Set(["True", "False", "None"]);
  const TOKEN = /(#[^\n]*)|("[^"\n]*"|'[^'\n]*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|([\s\S])/g;
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  for (const block of document.querySelectorAll("pre code")) {
    let html = "", afterDef = false, m;
    const src = block.textContent;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(src))) {
      const [all, comment, str, num, word] = m;
      if (comment) html += `<span class="c">${esc(comment)}</span>`;
      else if (str) html += `<span class="s">${esc(str)}</span>`;
      else if (num) html += `<span class="n">${num}</span>`;
      else if (word) {
        if (afterDef) html += `<span class="f">${word}</span>`;
        else if (KEYWORDS.has(word)) html += `<span class="k">${word}</span>`;
        else if (VALUES.has(word)) html += `<span class="n">${word}</span>`;
        else html += word;
        afterDef = word === "def";
        continue;
      } else html += esc(all);
      if (!/\s/.test(all)) afterDef = false;
    }
    block.innerHTML = html;
  }
})();
