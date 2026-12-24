/**
 * Citation formatters — IEEE, BibTeX, plain text.
 *
 * Data comes from the `publications` collection. Fields we use:
 *   title, authors[], year, journal, work_type, doi, issn, isbn, source_url
 *
 * Missing fields degrade gracefully (skipped, not shown as "undefined").
 */

// ---------------------------------------------------------------------------
// Author normalization
// ---------------------------------------------------------------------------

/**
 * True if `s` looks like initials (1–3 letters, optionally with dots).
 *   "A"    → true
 *   "A."   → true
 *   "AD"   → true
 *   "A.D." → true
 *   "Khan" → false
 *   "Patil"→ false
 */
function isInitials(s) {
  if (!s) return false;
  const clean = s.replace(/[^A-Za-z]/g, "");
  if (!clean || clean.length > 3) return false;
  return clean === clean.toUpperCase() || clean.length === 1;
}

/**
 * Convert an author string into "F. Lastname" format.
 *
 * Handles:
 *   "P. Khobragade"       → "P. Khobragade"
 *   "Khobragade, P."      → "P. Khobragade"
 *   "Prashant Khobragade" → "P. Khobragade"
 *   "Khobragade"          → "Khobragade"
 *   "Khan A."             → "A. Khan"
 *   "A. K. Soni"          → "A. K. Soni"
 *   "Soni A. K."          → "A. K. Soni"
 */
function toIeeeAuthor(name) {
  if (!name) return "";
  const n = name.trim();

  // Case 1: "Lastname, Firstname M."
  if (n.includes(",")) {
    const [last, first] = n.split(",").map((s) => s.trim());
    if (!first) return last;
    const initials = first
      .split(/\s+/)
      .filter(Boolean)
      .map((word) => word[0].toUpperCase() + ".")
      .join(" ");
    return `${initials} ${last}`;
  }

  const parts = n.split(/\s+/).filter(Boolean);
  if (parts.length === 1) return parts[0];

  // Heuristic: is the LAST token initials? (surname-first order)
  const lastToken = parts[parts.length - 1];
  let last, firstNames;

  if (isInitials(lastToken)) {
    // "Khan A." or "Soni A. K." → surname is first token
    last = parts[0];
    firstNames = parts.slice(1);
  } else {
    // "A. Khan" or "A. K. Soni" → surname is last token
    last = parts[parts.length - 1];
    firstNames = parts.slice(0, -1);
  }

  const initials = firstNames
    .filter(Boolean)
    .map((word) => word[0].toUpperCase() + ".")
    .join(" ");

  return `${initials} ${last}`.trim();
}

/**
 * Canonical dedup key for an author name.
 * Format-agnostic:
 *   "Khan A."       → "khan a"
 *   "A Khan"        → "khan a"
 *   "CH Patil"      → "patil c"
 *   "C. Patil"      → "patil c"
 *   "Patil, C. H."  → "patil c"
 */
function normalizeAuthorKey(a) {
  if (!a) return "";
  const raw = String(a).trim();
  if (!raw) return "";

  let last, first;

  if (raw.includes(",")) {
    const [l, f = ""] = raw.split(",", 2).map((x) => x.trim());
    last = l;
    first = f;
  } else {
    const parts = raw.split(/\s+/).filter(Boolean);
    if (parts.length < 2) {
      return parts[0].toLowerCase().replace(/[^a-z]/g, "");
    }
    if (isInitials(parts[parts.length - 1])) {
      // "Khan A." → last="Khan", first="A."
      last = parts[0];
      first = parts.slice(1).join(" ");
    } else {
      // "A. Khan" → last="Khan", first="A."
      last = parts[parts.length - 1];
      first = parts.slice(0, -1).join(" ");
    }
  }

  const lastClean = last.toLowerCase().replace(/[^a-z]/g, "");
  if (!lastClean) return "";

  const firstClean = first.toLowerCase().replace(/[^a-z ]/g, " ").trim();
  const tokens = firstClean.split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return lastClean;

  return `${lastClean} ${tokens[0][0]}`;
}

/**
 * Return (surname_lower, Set_of_initials_lower) for fuzzy dedup.
 *   "N. S. Chavhan"     → ["chavhan", {"n", "s"}]
 *   "A. N. S. Chavhan"  → ["chavhan", {"a", "n", "s"}]
 *   "Chavhan, N. S."    → ["chavhan", {"n", "s"}]
 *   "Khan"              → ["khan", {}]
 */
function authorTokens(name) {
  if (!name) return ["", new Set()];
  const raw = String(name).trim();
  if (!raw) return ["", new Set()];

  let last, first;

  if (raw.includes(",")) {
    const [l, f = ""] = raw.split(",", 1).map((x) => x.trim());
    last = l;
    first = f;
  } else {
    const parts = raw.split(/\s+/).filter(Boolean);
    if (parts.length === 1) {
      return [parts[0].toLowerCase().replace(/[^a-z]/g, ""), new Set()];
    }
    if (isInitials(parts[parts.length - 1])) {
      last = parts[0];
      first = parts.slice(1).join(" ");
    } else {
      last = parts[parts.length - 1];
      first = parts.slice(0, -1).join(" ");
    }
  }

  const surname = last.toLowerCase().replace(/[^a-z]/g, "");
  const initials = new Set();
  for (const tok of (first || "").match(/[A-Za-z]+/g) || []) {
    if (tok) initials.add(tok[0].toLowerCase());
  }
  return [surname, initials];
}

/**
 * Same person if:
 *   - surname matches exactly, AND
 *   - one initials-set overlaps the other
 *   - if either has no initials, only exact match counts
 */
function isSameAuthor(a, b) {
  const [la, ia] = authorTokens(a);
  const [lb, ib] = authorTokens(b);
  if (!la || !lb) return false;
  if (la !== lb) return false;

  if (ia.size === 0 || ib.size === 0) {
    return ia.size === ib.size;
  }
  // One set must be a subset of the other
  const iaSubsetOfIb = [...ia].every((x) => ib.has(x));
  const ibSubsetOfIa = [...ib].every((x) => ia.has(x));
  return iaSubsetOfIb || ibSubsetOfIa;
}

function formatAuthorsIeee(authors) {
  if (!authors || authors.length === 0) return "";

  // Step 1 — exact dedup by normalized key
  const seen = new Set();
  const uniqueRaw = [];
  for (const a of authors) {
    if (!a) continue;
    const k = normalizeAuthorKey(a);
    if (!k || seen.has(k)) continue;
    seen.add(k);
    uniqueRaw.push(a);
  }

  // Step 2 — IEEE format
  const list = uniqueRaw.map(toIeeeAuthor).filter(Boolean);

  // Step 3 — fuzzy dedup (same surname + overlapping initials)
  const deduped = [];
  for (const c of list) {
    if (deduped.some((kept) => isSameAuthor(c, kept))) continue;
    deduped.push(c);
  }

  if (deduped.length === 1) return deduped[0];
  if (deduped.length === 2) return `${deduped[0]} and ${deduped[1]}`;
  if (deduped.length >= 7) return `${deduped[0]} et al.`;

  return `${deduped.slice(0, -1).join(", ")} and ${deduped[deduped.length - 1]}`;
}

// ---------------------------------------------------------------------------
// IEEE
// ---------------------------------------------------------------------------
export function formatIeee(paper) {
  if (!paper) return "";

  const parts = [];

  const authors = formatAuthorsIeee(paper.authors || []);
  if (authors) parts.push(authors + ",");

  if (paper.title) {
    parts.push(`"${paper.title.trim()},"`);
  }

  const venueParts = [];
  if (paper.journal) venueParts.push(paper.journal.trim());
  if (paper.year) venueParts.push(String(paper.year));

  if (venueParts.length) parts.push(venueParts.join(", ") + ",");

  if (paper.pages) {
    parts.push(`pp. ${paper.pages},`);
  }

  if (paper.doi) {
    parts.push(`doi: ${paper.doi}.`);
  } else if (paper.source_url) {
    parts.push(`${paper.source_url}.`);
  }

  return parts.join(" ").replace(/\s+/g, " ").trim();
}

// ---------------------------------------------------------------------------
// BibTeX
// ---------------------------------------------------------------------------
function bibtexKey(paper) {
  const firstAuthor = (paper.authors || [])[0] || "unknown";
  const last = firstAuthor.split(/[\s,]+/).filter(Boolean).pop() || "unknown";
  const surname = last.toLowerCase().replace(/[^a-z]/g, "");

  const year = paper.year || "n.d.";

  const firstTitleWord =
    (paper.title || "")
      .split(/\s+/)
      .find((w) => w.length > 3)
      ?.toLowerCase()
      .replace(/[^a-z]/g, "") || "paper";

  return `${surname}${year}${firstTitleWord}`;
}

function bibtexAuthors(authors) {
  if (!authors || authors.length === 0) return "";
  return authors
    .filter(Boolean)
    .map((a) => {
      const n = a.trim();
      if (n.includes(",")) return n;
      const parts = n.split(/\s+/).filter(Boolean);
      if (parts.length === 1) return parts[0];

      // If last token is initials, source was "Surname Initials" → swap
      if (isInitials(parts[parts.length - 1])) {
        const surname = parts[0];
        const initials = parts.slice(1).join(" ");
        return `${surname}, ${initials}`;
      }
      const surname = parts[parts.length - 1];
      const firstNames = parts.slice(0, -1).join(" ");
      return `${surname}, ${firstNames}`;
    })
    .join(" and ");
}

export function formatBibtex(paper) {
  if (!paper) return "";

  const type = /conference|proceedings/i.test(paper.work_type || "")
    ? "inproceedings"
    : /book/i.test(paper.work_type || "")
      ? "inbook"
      : /journal|article/i.test(paper.work_type || "")
        ? "article"
        : "misc";

  const key = bibtexKey(paper);

  const lines = [`@${type}{${key},`];
  if (paper.title) lines.push(`  title = {${paper.title.trim()}},`);
  if (paper.authors?.length)
    lines.push(`  author = {${bibtexAuthors(paper.authors)}},`);
  if (paper.journal)
    lines.push(
      `  ${type === "article" ? "journal" : "booktitle"} = {${paper.journal.trim()}},`
    );
  if (paper.year) lines.push(`  year = {${paper.year}},`);
  if (paper.pages) lines.push(`  pages = {${paper.pages}},`);
  if (paper.doi) lines.push(`  doi = {${paper.doi}},`);

  lines.push("}");
  return lines.join("\n");
}

// ---------------------------------------------------------------------------
// Plain
// ---------------------------------------------------------------------------
export function formatPlain(paper) {
  if (!paper) return "";

  const lines = [];
  if (paper.title) lines.push(paper.title.trim());
  if (paper.authors?.length) lines.push(paper.authors.join(", "));
  if (paper.journal) lines.push(paper.journal.trim());
  if (paper.year) lines.push(String(paper.year));
  if (paper.doi) lines.push(`DOI: ${paper.doi}`);
  else if (paper.source_url) lines.push(paper.source_url);

  return lines.join("\n");
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
export function getCitation(paper, format) {
  switch (format) {
    case "bibtex":
      return formatBibtex(paper);
    case "plain":
      return formatPlain(paper);
    case "ieee":
    default:
      return formatIeee(paper);
  }
}