/**
 * Canonical faculty display order.
 *
 * Mirrors backend/app/core/faculty_order.py.
 * Any faculty NOT in this list is appended at the end (alphabetical).
 */

export const FACULTY_ORDER = [
  "Dr. Mangala Madankar",
  "Dr. Apeksha Sakhare",
  "Prof. Neha Purohit",
  "Dr. Girish Talmale",
  "Dr. Atiya Khan",
  "Prof. Prashant K. Khobragade",
  "Dr. Prasad Lokulwar",
  "Dr. Shruti Thakur",
  "Dr. Sarika Khandelwal",
  "Prof. Ashish Soni",
  "Prof. Anuradha Joshi",
  "Prof. Imran Ahmad",
  "Prof. Mrunali Dhone",
  "Dr. Aditya Turankar",
  "Prof. Sonali Bhardwaj",
  "Prof. Wani Bisen",
  "Dr. Sonia Bajaj",
];

const ORDER_MAP = new Map(
  FACULTY_ORDER.map((name, i) => [name.trim().toLowerCase(), i])
);

/**
 * Return the numeric position for a faculty name.
 * Unknown names go after the canonical list.
 */
export function facultyOrderIndex(name) {
  const key = (name || "").trim().toLowerCase();
  return ORDER_MAP.has(key) ? ORDER_MAP.get(key) : 9999;
}

/**
 * Sort an array of { name } objects in canonical order.
 */
export function sortFaculty(items) {
  return [...items].sort((a, b) => {
    const ia = facultyOrderIndex(a.name);
    const ib = facultyOrderIndex(b.name);
    if (ia !== ib) return ia - ib;
    return (a.name || "").localeCompare(b.name || "");
  });
}