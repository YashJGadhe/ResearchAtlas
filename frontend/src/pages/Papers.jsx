import { useEffect, useMemo, useState } from "react";
import Navbar from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../components/Toast.jsx";
import { papersApi } from "../api/papersApi.js";
import MultiSelect from "../components/MultiSelect.jsx";
import PaperMobileCard from "../components/PaperMobileCard.jsx";
import FiltersDrawer from "../components/FiltersDrawer.jsx";
import ConfirmDeleteModal from "../components/ConfirmDeleteModal.jsx";
import PaperDetailModal from "../components/PaperDetailModal.jsx";
import IeeeDownloadModal from "../components/IeeeDownloadModal.jsx";
import DualScrollTable from "../components/DualScrollTable.jsx";

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const ALL_FACULTY = "__all__";
const NEW_WINDOW_MS = 24 * 60 * 60 * 1000; // 24 hours

const ALL_COLUMNS = [
  { key: "sr", label: "Sr", always: true },
  { key: "faculty", label: "Faculty" },
  { key: "title", label: "Title", always: true },
  { key: "year", label: "Year" },
  { key: "date", label: "Date" },
  { key: "authors", label: "Authors" },
  { key: "contributors", label: "Contributors" },
  { key: "source", label: "Source" },
  { key: "work_type", label: "Work Type" },
  { key: "journal", label: "Journal" },
  { key: "quartile", label: "Quartile" },
  { key: "joint", label: "Joint" },
  { key: "doi", label: "DOI" },
  { key: "issn", label: "ISSN" },
  { key: "isbn", label: "ISBN" },
  { key: "wos_uid", label: "WOS UID" },
  { key: "url", label: "Link" },
];

const DEFAULT_VISIBLE_SINGLE = [
  "sr",
  "title",
  "year",
  "authors",
  "source",
  "work_type",
  "quartile",
  "joint",
  "wos_uid",
  "doi",
  "url",
];

const DEFAULT_VISIBLE_ALL = [
  "sr",
  "faculty",
  "title",
  "year",
  "authors",
  "source",
  "work_type",
  "quartile",
  "joint",
  "doi",
  "url",
];

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

const EMPTY_FILTERS = {
  year: [],
  month: "",
  dateFrom: "",
  dateTo: "",
  workType: [],
  source: [],
  quartile: [],
  joint: "",
  query: "",
  doi: "all", // "all" | "has" | "none"
};

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------
export default function Papers() {
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();
  const isAdmin = user?.role === "admin" && viewMode !== "faculty";
  const isFacultyView = user?.role === "faculty" || viewMode === "faculty";

  // ---- State ----
  const [facultyList, setFacultyList] = useState([]);
  const [selectedId, setSelectedId] = useState(ALL_FACULTY);
  const [papers, setPapers] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingPapers, setLoadingPapers] = useState(false);
  const [rd1Downloading, setRd1Downloading] = useState(false);
  const [fetching, setFetching] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [confirmRefresh, setConfirmRefresh] = useState(false);
  const [selectedSources, setSelectedSources] = useState(["orcid"]);
  const [showOnlyNew, setShowOnlyNew] = useState(false);

  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [visible, setVisible] = useState(DEFAULT_VISIBLE_ALL);
  const [showColumnPicker, setShowColumnPicker] = useState(false);

  const [fetchingAll, setFetchingAll] = useState(false);
  const [confirmFetchAll, setConfirmFetchAll] = useState(false);

  const [downloadingAll, setDownloadingAll] = useState(false);

  const [sortBy, setSortBy] = useState("year");
  const [sortDir, setSortDir] = useState("desc");
  const [filtersDrawerOpen, setFiltersDrawerOpen] = useState(false);
  
  // --- PAGINATION & GROUPING STATE ---
  const [pageSize, setPageSize] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);
  const [groupByPublication, setGroupByPublication] = useState(false); // default OFF
  const [confirmDeleteFaculty, setConfirmDeleteFaculty] = useState(false);
  const [previewPaper, setPreviewPaper] = useState(null);
  const [showIeeeModal, setShowIeeeModal] = useState(false);
  const [ieeeDownloading, setIeeeDownloading] = useState(false);
  const [confirmDeleteFiltered, setConfirmDeleteFiltered] = useState(false);

  // ---- Derived ----
  const isAllMode = selectedId === ALL_FACULTY;

  const selectedFaculty = useMemo(
    () => facultyList.find((f) => f.id === selectedId),
    [facultyList, selectedId],
  );

  const sourceAvailability = useMemo(() => {
    if (isAllMode) {
      return {
        orcid: facultyList.some((f) => f.orcid_id),
        scopus: facultyList.some((f) => f.scopus_author_id),
        wos: facultyList.some((f) => f.wos_author_id),
        google_scholar: facultyList.some((f) => f.google_scholar_id),
      };
    }
    return {
      orcid: !!selectedFaculty?.orcid_id,
      scopus: !!selectedFaculty?.scopus_author_id,
      wos: !!selectedFaculty?.wos_author_id,
      google_scholar: !!selectedFaculty?.google_scholar_id,
    };
  }, [isAllMode, facultyList, selectedFaculty]);

  const sourceCoverage = useMemo(() => {
    const total = facultyList.length;
    return {
      orcid: facultyList.filter((f) => f.orcid_id).length,
      scopus: facultyList.filter((f) => f.scopus_author_id).length,
      wos: facultyList.filter((f) => f.wos_author_id).length,
      google_scholar: facultyList.filter((f) => f.google_scholar_id).length,
      total,
    };
  }, [facultyList]);

  async function handleDownloadRd1() {
    setRd1Downloading(true);
    try {
      const filename = await papersApi.exportRd1();
      showToast(`Downloaded ${filename}`, "success");
    } catch (err) {
      showToast(err?.response?.data?.detail || "R&D1 export failed.", "error");
    } finally {
      setRd1Downloading(false);
    }
  }

  // ---- Load faculty list ----
  async function loadFacultyList() {
    setLoadingList(true);
    try {
      const res = await papersApi.facultyList();
      const items = res.items || [];
      setFacultyList(items);

      if (isFacultyView && items.length > 0) {
        setSelectedId(items[0].id);
      } else if (items.length > 0) {
        setSelectedId(ALL_FACULTY);
      }
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Failed to load faculty.",
        "error",
      );
    } finally {
      setLoadingList(false);
    }
  }

  useEffect(() => {
    loadFacultyList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewMode]);

  // ---- Load papers on selection or grouping change ----
  useEffect(() => {
    let cancelled = false;
    setLoadingPapers(true);
    setFilters(EMPTY_FILTERS);

    (async () => {
      try {
        if (isAllMode) {
          const res = await papersApi.listAllPapers(
            groupByPublication ? "publication" : "faculty"
          );
          if (!cancelled) setPapers(res.items || []);
        } else if (selectedId) {
          const res = await papersApi.listForFaculty(selectedId);
          if (!cancelled) setPapers(res.items || []);
        } else {
          if (!cancelled) setPapers([]);
        }
      } catch (err) {
        if (!cancelled) {
          setPapers([]);
          showToast(
            err?.response?.data?.detail || "Failed to load papers.",
            "error",
          );
        }
      } finally {
        if (!cancelled) setLoadingPapers(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [selectedId, isAllMode, groupByPublication, showToast]);

  // ---- Swap visible columns when mode changes ----
  useEffect(() => {
    setVisible(isAllMode ? DEFAULT_VISIBLE_ALL : DEFAULT_VISIBLE_SINGLE);
  }, [isAllMode]);

  // ---- Flag papers as "new" (< 24h old) ----
  const papersWithNewFlag = useMemo(() => {
    const now = Date.now();
    return papers.map((p) => {
      const ts = p.created_at
        ? new Date(p.created_at).getTime()
        : p.fetched_at
          ? new Date(p.fetched_at).getTime()
          : 0;
      return {
        ...p,
        __isNew: ts > 0 && now - ts < NEW_WINDOW_MS,
      };
    });
  }, [papers]);

  const newCount = useMemo(
    () => papersWithNewFlag.filter((p) => p.__isNew).length,
    [papersWithNewFlag],
  );

  // ---- Filter options ----
  const yearOptions = useMemo(() => {
    const s = new Set();
    papers.forEach((p) => {
      if (p.year) s.add(p.year);
    });
    return Array.from(s).sort((a, b) => b - a);
  }, [papers]);

  const workTypeOptions = useMemo(() => {
    const s = new Set();
    papers.forEach((p) => {
      if (p.work_type) s.add(p.work_type);
    });
    return Array.from(s).sort();
  }, [papers]);

  const sourceOptions = useMemo(() => {
    const s = new Set();
    papers.forEach((p) => {
      const srcs = p.sources || (p.source ? [p.source] : []);
      srcs.forEach((x) => s.add(x));
    });
    return Array.from(s).sort();
  }, [papers]);

  // ---- Filter + sort ----
  const filteredPapers = useMemo(() => {
    const q = filters.query.trim().toLowerCase();

    let out = papersWithNewFlag.filter((p) => {
      // When "Group by Paper" is ON, show ONLY papers shared by 2+ faculty
      if (groupByPublication && !isAllMode) return false;
      if (groupByPublication && (p.faculty_count || 1) < 2) return false;

      if (showOnlyNew && !p.__isNew) return false;

      if (filters.year.length > 0 && !filters.year.includes(String(p.year))) {
        return false;
      }

      if (filters.month) {
        const m = (p.date || "").split("-")[1];
        const target = String(filters.month).padStart(2, "0");
        if (m !== target) return false;
      }

      if (filters.dateFrom && (p.date || "") < filters.dateFrom) return false;
      if (filters.dateTo && (p.date || "") > filters.dateTo) return false;

      if (
        filters.workType.length > 0 &&
        !filters.workType.includes(p.work_type)
      ) {
        return false;
      }

      if (filters.source.length > 0) {
        const srcs = p.sources || (p.source ? [p.source] : []);
        if (!filters.source.some((s) => srcs.includes(s))) return false;
      }

      if (filters.quartile.length > 0) {
        const q_ = p.quartile || "unknown";
        if (!filters.quartile.includes(q_)) return false;
      }

      if (filters.joint) {
        if (filters.joint === "any" && !p.is_any_joint) return false;
        if (filters.joint === "internal" && !p.is_internal_joint) return false;
        if (filters.joint === "external" && !p.is_external_joint) return false;
        if (filters.joint === "none" && !p.is_single_author) return false;
        if (filters.joint === "unknown" && !p.has_no_authors) return false;
      }

      if (filters.doi === "has" && !p.doi) return false;
      if (filters.doi === "none" && p.doi) return false;

      if (q) {
        const facultyNamesStr = p.faculties
          ? p.faculties.map((f) => f.name).join(" ")
          : p.faculty_name || "";
        const hay = [
          p.title,
          facultyNamesStr,
          (p.authors || []).join(" "),
          p.doi,
          p.journal,
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    out = [...out].sort((a, b) => {
      let va, vb;
      if (sortBy === "year") {
        va = a.year ?? 0;
        vb = b.year ?? 0;
      } else if (sortBy === "title") {
        va = (a.title || "").toLowerCase();
        vb = (b.title || "").toLowerCase();
      } else if (sortBy === "date") {
        va = a.date || "";
        vb = b.date || "";
      } else if (sortBy === "faculty") {
        const nameA = a.faculties
          ? a.faculties.map((f) => f.name).join(", ")
          : a.faculty_name || "";
        const nameB = b.faculties
          ? b.faculties.map((f) => f.name).join(", ")
          : b.faculty_name || "";
        va = nameA.toLowerCase();
        vb = nameB.toLowerCase();
      } else return 0;
      if (va < vb) return sortDir === "asc" ? -1 : 1;
      if (va > vb) return sortDir === "asc" ? 1 : -1;
      return 0;
    });

    return out;
  }, [papersWithNewFlag, filters, sortBy, sortDir, showOnlyNew, groupByPublication, isAllMode]);

  // --- Reset page when filters change ---
  useEffect(() => {
    setCurrentPage(1);
  }, [filters, showOnlyNew, selectedId, groupByPublication]);

  const activeFilterCount = useMemo(() => {
    let count = 0;
    if (filters.year.length) count++;
    if (filters.month) count++;
    if (filters.dateFrom) count++;
    if (filters.dateTo) count++;
    if (filters.workType.length) count++;
    if (filters.source.length) count++;
    if (filters.quartile.length) count++;
    if (filters.joint) count++;
    if (filters.query) count++;
    if (filters.doi && filters.doi !== "all") count++;
    return count;
  }, [filters]);

  // --- Pagination Slicing ---
  const totalFilteredCount = filteredPapers.length;
  const totalPages = Math.ceil(totalFilteredCount / pageSize) || 1;
  const safePage = Math.min(currentPage, totalPages);
  
  const paginatedPapers = useMemo(() => {
    const start = (safePage - 1) * pageSize;
    return filteredPapers.slice(start, start + pageSize);
  }, [filteredPapers, safePage, pageSize]);

  // ---- Actions ----
  async function doFetch(force = false) {
    if (isAllMode || !selectedFaculty) return;
    setFetching(true);
    setConfirmRefresh(false);
    try {
      const res = await papersApi.fetchPapers(
        selectedId,
        selectedSources,
        force,
      );
      if (res.cached) {
        showToast(`Cache is fresh (${res.total} papers).`, "info");
      } else {
        showToast(
          `Fetched ${res.total} papers (${res.inserted} new, ${res.updated} updated)`,
          "success",
        );
      }
      const [fresh, list] = await Promise.all([
        papersApi.listForFaculty(selectedId),
        papersApi.facultyList(),
      ]);
      setPapers(fresh.items || []);
      setFacultyList(list.items || []);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Fetch failed.", "error");
    } finally {
      setFetching(false);
    }
  }

  function handleFetchClick() {
    if (isAllMode) return;
    if (
      selectedFaculty?.papers_fetched_at &&
      isRecent(selectedFaculty.papers_fetched_at)
    ) {
      setConfirmRefresh(true);
    } else {
      doFetch(false);
    }
  }

  async function doFetchAll() {
    setConfirmFetchAll(false);
    setFetchingAll(true);
    showToast(
      "Fetching papers for all faculty. This may take a few minutes…",
      "info",
      6000,
    );
    try {
      const res = await papersApi.fetchAllPapers({
        sources: selectedSources,
        force: true,
        skipRecentHours: 0,
      });
      const summary =
        `Done in ${res.duration_seconds}s · ` +
        `${res.successful} success, ${res.partial} partial, ${res.failed} failed` +
        ` · ${res.total_papers} papers total`;
      showToast(summary, res.failed > 0 ? "warning" : "success", 8000);

      const list = await papersApi.facultyList();
      setFacultyList(list.items || []);
      if (isAllMode) {
        const all = await papersApi.listAllPapers(
          groupByPublication ? "publication" : "faculty"
        );
        setPapers(all.items || []);
      } else if (selectedId) {
        const fresh = await papersApi.listForFaculty(selectedId);
        setPapers(fresh.items || []);
      }
    } catch (err) {
      showToast(err?.response?.data?.detail || "Bulk fetch failed.", "error");
    } finally {
      setFetchingAll(false);
    }
  }

  // ---- Single-faculty Excel export ----
  async function handleDownloadExcel() {
    if (isAllMode) {
      showToast(
        "Excel export is available only when a specific faculty is selected.",
        "info",
      );
      return;
    }
    if (!selectedFaculty) return;
    setDownloading(true);
    try {
      const clean = filteredPapers.map((p) => ({
        title: p.title,
        year: p.year,
        date: p.date,
        authors: p.authors,
        contributors: p.contributors,
        sources: p.sources || (p.source ? [p.source] : []),
        work_type: p.work_type,
        journal: p.journal,
        doi: p.doi,
        issn: p.issn,
        isbn: p.isbn,
        wos_uid: p.wos_uid,
        source_url: p.source_url,
      }));

      const activeFilters = {};
      if (filters.year.length) activeFilters.year = filters.year.join(", ");
      if (filters.month) activeFilters.month = filters.month;
      if (filters.dateFrom) activeFilters.dateFrom = filters.dateFrom;
      if (filters.dateTo) activeFilters.dateTo = filters.dateTo;
      if (filters.workType.length)
        activeFilters.workType = filters.workType.join(", ");
      if (filters.source.length)
        activeFilters.source = filters.source.join(", ");
      if (filters.quartile.length)
        activeFilters.quartile = filters.quartile.join(", ");
      if (filters.joint) activeFilters.joint = filters.joint;
      if (filters.query) activeFilters.query = filters.query;

      const filename = await papersApi.exportPapers({
        facultyId: selectedFaculty.id,
        papers: clean,
        columns: visible,
        filters: activeFilters,
      });

      showToast(`Downloaded ${filename}`, "success");
    } catch (err) {
      showToast(err?.response?.data?.detail || "Download failed.", "error");
    } finally {
      setDownloading(false);
    }
  }

  async function handleDownloadAllExcel() {
    setDownloadingAll(true);
    try {
      const clean = filteredPapers.map((p) => ({
        title: p.title,
        year: p.year,
        date: p.date,
        authors: p.authors,
        contributors: p.contributors,
        sources: p.sources || (p.source ? [p.source] : []),
        work_type: p.work_type,
        journal: p.journal,
        doi: p.doi,
        issn: p.issn,
        isbn: p.isbn,
        wos_uid: p.wos_uid,
        source_url: p.source_url,
        quartile: p.quartile,
        is_any_joint: p.is_any_joint,
        is_internal_joint: p.is_internal_joint,
        is_external_joint: p.is_external_joint,
        faculty_name: p.faculties
          ? p.faculties.map((f) => f.name).join(", ")
          : p.faculty_name,
      }));

      const activeFilters = {};
      if (filters.year.length) activeFilters.year = filters.year.join(", ");
      if (filters.month) activeFilters.month = filters.month;
      if (filters.dateFrom) activeFilters.dateFrom = filters.dateFrom;
      if (filters.dateTo) activeFilters.dateTo = filters.dateTo;
      if (filters.workType.length)
        activeFilters.workType = filters.workType.join(", ");
      if (filters.source.length)
        activeFilters.source = filters.source.join(", ");
      if (filters.quartile.length)
        activeFilters.quartile = filters.quartile.join(", ");
      if (filters.joint) activeFilters.joint = filters.joint;
      if (filters.query) activeFilters.query = filters.query;

      const filename = await papersApi.exportAllPapers({
        papers: clean,
        columns: visible,
        filters: activeFilters,
      });

      showToast(`Downloaded ${filename}`, "success");
    } catch (err) {
      showToast(err?.response?.data?.detail || "Download failed.", "error");
    } finally {
      setDownloadingAll(false);
    }
  }

  function clearFilters() {
    setFilters(EMPTY_FILTERS);
    setShowOnlyNew(false);
  }

  async function handleDeleteFacultyPapers() {
    if (isAllMode || !selectedFaculty) return;
    try {
      const res = await papersApi.deleteFacultyPapers(selectedFaculty.id);
      showToast(
        `Deleted ${res.deleted} papers for ${selectedFaculty.name}`,
        "success",
      );
      setPapers([]);
      setConfirmDeleteFaculty(false);
      const list = await papersApi.facultyList();
      setFacultyList(list.items || []);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Delete failed.", "error");
      throw err;
    }
  }

  function toggleColumn(key) {
    setVisible((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key],
    );
  }

  function handleSort(key) {
    if (sortBy === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(key);
      setSortDir("desc");
    }
  }

  function buildActiveFilters() {
    return {
      year: filters.year,
      month: filters.month,
      dateFrom: filters.dateFrom,
      dateTo: filters.dateTo,
      workType: filters.workType,
      source: filters.source,
      quartile: filters.quartile,
      joint: filters.joint,
      query: filters.query,
      doi: filters.doi,
    };
  }

  async function handleIeeeDownload({ includeAlphabetical }) {
    setIeeeDownloading(true);
    try {
      const filename = await papersApi.exportIeeeCitations({
        filters: buildActiveFilters(),
        facultyId: isAllMode ? null : selectedId,
        includeAlphabetical,
      });
      showToast(`Downloaded ${filename}`, "success");
      setShowIeeeModal(false);
    } catch (err) {
      showToast(err?.response?.data?.detail || "IEEE export failed.", "error");
    } finally {
      setIeeeDownloading(false);
    }
  }

  async function handleDeleteFiltered() {
    try {
      const res = await papersApi.deleteBulk({
        facultyId: isAllMode ? null : selectedId,
        filters: buildActiveFilters(),
      });
      showToast(`Deleted ${res.deleted} papers`, "success");
      setConfirmDeleteFiltered(false);
      if (isAllMode) {
        const all = await papersApi.listAllPapers(
          groupByPublication ? "publication" : "faculty"
        );
        setPapers(all.items || []);
      } else if (selectedId) {
        const fresh = await papersApi.listForFaculty(selectedId);
        setPapers(fresh.items || []);
      }
      const list = await papersApi.facultyList();
      setFacultyList(list.items || []);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Bulk delete failed.", "error");
      throw err;
    }
  }

  // ---- Render ----
  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
      <Navbar />

      <main
        className="container"
        style={{
          paddingTop: "var(--space-6)",
          paddingBottom: "var(--space-10)",
        }}
      >
        <div style={{ marginBottom: "var(--space-6)" }}>
          <h1 style={{ marginBottom: 4 }}>Research Papers</h1>
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            Publications aggregated from ORCID, Scopus, Web of Science, and
            Google Scholar.
          </p>
        </div>

        {/* Top controls */}
        <div
          className="card papers-toolbar"
          style={{
            padding: "var(--space-4)",
            marginBottom: "var(--space-4)",
          }}
        >
          <div className="papers-toolbar-faculty">
            <label style={labelStyle}>Faculty</label>
            <select
              className="input"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              disabled={loadingList || isFacultyView}
            >
              {loadingList ? (
                <option>Loading…</option>
              ) : isFacultyView ? (
                facultyList.length > 0 ? (
                  <option value={facultyList[0].id}>
                    {facultyList[0].name}
                    {facultyList[0].paper_count > 0
                      ? ` (${facultyList[0].paper_count})`
                      : ""}
                  </option>
                ) : (
                  <option>No profile linked</option>
                )
              ) : (
                <>
                  <option value={ALL_FACULTY}>
                    All Faculty (
                    {facultyList.reduce((s, f) => s + (f.paper_count || 0), 0)})
                  </option>
                  {facultyList.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name}
                      {f.paper_count > 0 ? ` (${f.paper_count})` : ""}
                      {f.orcid_id ? "" : " — no ORCID"}
                    </option>
                  ))}
                </>
              )}
            </select>
          </div>

          <div className="spacer" />

          <div className="papers-toolbar-actions">
            {isAllMode && (
              <button
                type="button"
                className={`btn ${groupByPublication ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setGroupByPublication((v) => !v)}
                title="Switch between Individual Faculty Links table and Grouped by Paper table"
              >
                {groupByPublication ? "Grouped Table ✓" : "Group by Paper"}
              </button>
            )}
            <button
              className="btn btn-secondary"
              onClick={() => setShowColumnPicker((v) => !v)}
              title="Choose visible columns"
            >
              Columns
            </button>

            {!isAllMode && filteredPapers.length > 0 && (
              <button
                className="btn btn-secondary"
                onClick={handleDownloadExcel}
                disabled={downloading || !selectedFaculty}
                title="Download the currently filtered papers as Excel"
              >
                {downloading ? (
                  <>
                    <span className="spinner" /> Downloading…
                  </>
                ) : (
                  "Download Excel"
                )}
              </button>
            )}

            {!isFacultyView && filteredPapers.length > 0 && (
              <button
                className="btn btn-secondary"
                onClick={handleDownloadAllExcel}
                disabled={downloadingAll || groupByPublication}
                title={
                  groupByPublication
                    ? "Turn off Group by Paper to export faculty-level Excel"
                    : "Download all filtered papers as a multi-sheet Excel"
                }
              >
                {downloadingAll ? (
                  <>
                    <span className="spinner" /> Downloading…
                  </>
                ) : (
                  "Download Excel (All)"
                )}
              </button>
            )}

            {isAdmin && filteredPapers.length > 0 && (
              <button
                className="btn btn-secondary"
                onClick={() => setShowIeeeModal(true)}
                disabled={ieeeDownloading || groupByPublication}
                title={
                  groupByPublication
                    ? "Turn off Group by Paper to export IEEE citations"
                    : "Download IEEE-format citations as a Word document"
                }
              >
                {ieeeDownloading ? (
                  <>
                    <span className="spinner" /> Generating…
                  </>
                ) : (
                  "IEEE Citations (.docx)"
                )}
              </button>
            )}

            {isAdmin && (
              <button
                className="btn btn-secondary"
                onClick={handleDownloadRd1}
                disabled={rd1Downloading}
                title="Download the R&D1 report (all faculty, single sheet)"
              >
                {rd1Downloading ? (
                  <>
                    <span className="spinner" /> Generating…
                  </>
                ) : (
                  "R&D1 Report"
                )}
              </button>
            )}

            {isAdmin && (
              <button
                className="btn btn-secondary"
                onClick={() => setConfirmFetchAll(true)}
                disabled={fetchingAll || fetching}
                title="Fetch papers for every active faculty"
              >
                {fetchingAll ? (
                  <>
                    <span className="spinner" /> Fetching all…
                  </>
                ) : (
                  "Fetch all faculty papers"
                )}
              </button>
            )}

            {isAdmin && !isAllMode && (
              <>
                <button
                  className="btn btn-secondary"
                  onClick={() => doFetch(true)}
                  disabled={fetching || fetchingAll || !selectedFaculty}
                  title="Bypass the 24-hour cache and re-fetch from all selected sources"
                >
                  {fetching ? (
                    <>
                      <span className="spinner" /> Fetching…
                    </>
                  ) : (
                    "Force refresh"
                  )}
                </button>

                <button
                  className="btn btn-primary"
                  onClick={handleFetchClick}
                  disabled={fetching || fetchingAll || !selectedFaculty}
                  title="Fetch papers (uses cache if it's fresh)"
                >
                  {fetching ? (
                    <>
                      <span className="spinner" /> Fetching…
                    </>
                  ) : (
                    "Fetch papers"
                  )}
                </button>

                <button
                  className="btn btn-ghost"
                  onClick={() => setConfirmDeleteFaculty(true)}
                  disabled={fetching || fetchingAll || papers.length === 0}
                  style={{ color: "var(--error)" }}
                  title="Permanently delete all papers for this faculty"
                >
                  Delete papers
                </button>
              </>
            )}
          </div>
        </div>

        {/* Column picker */}
        {showColumnPicker && (
          <div
            className="card"
            style={{
              padding: "var(--space-4)",
              marginBottom: "var(--space-4)",
              display: "flex",
              gap: "var(--space-3)",
              flexWrap: "wrap",
            }}
          >
            {ALL_COLUMNS.map((c) => (
              <label
                key={c.key}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  fontSize: 13,
                  color: c.always
                    ? "var(--text-tertiary)"
                    : "var(--text-primary)",
                  cursor: c.always ? "not-allowed" : "pointer",
                }}
                title={c.always ? "Always visible" : ""}
              >
                <input
                  type="checkbox"
                  checked={visible.includes(c.key)}
                  onChange={() => !c.always && toggleColumn(c.key)}
                  disabled={c.always}
                />
                {c.label}
              </label>
            ))}
          </div>
        )}

        {/* Source selector */}
        {isAdmin && (
          <div
            className="card"
            style={{
              padding: "var(--space-4)",
              marginBottom: "var(--space-4)",
            }}
          >
            <div className="row" style={{ marginBottom: "var(--space-3)" }}>
              <h3 style={{ fontSize: 14 }}>Sources to fetch</h3>
              <div className="spacer" />
              <span style={{ fontSize: 11, color: "var(--text-tertiary)" }}>
                {isAllMode
                  ? `Applied to all ${sourceCoverage.total} faculty`
                  : "ORCID is always included"}
              </span>
            </div>
            <div
              style={{
                display: "flex",
                gap: "var(--space-4)",
                flexWrap: "wrap",
              }}
            >
              <SourceCheckbox
                label="ORCID"
                warning={null}
                checked={true}
                disabled={true}
                onChange={() => {}}
                tooltip={
                  isAllMode
                    ? `${sourceCoverage.orcid} of ${sourceCoverage.total} faculty have ORCID`
                    : null
                }
              />
              <SourceCheckbox
                label="Scopus"
                warning={null}
                checked={selectedSources.includes("scopus")}
                disabled={!sourceAvailability.scopus}
                onChange={(checked) =>
                  setSelectedSources((prev) =>
                    checked
                      ? [...new Set([...prev, "scopus"])]
                      : prev.filter((s) => s !== "scopus"),
                  )
                }
                tooltip={
                  isAllMode
                    ? `${sourceCoverage.scopus} of ${sourceCoverage.total} faculty have Scopus`
                    : null
                }
              />
              <SourceCheckbox
                label="Web of Science"
                warning="⚠ 50 req/day limit"
                checked={selectedSources.includes("wos")}
                disabled={!sourceAvailability.wos}
                onChange={(checked) =>
                  setSelectedSources((prev) =>
                    checked
                      ? [...new Set([...prev, "wos"])]
                      : prev.filter((s) => s !== "wos"),
                  )
                }
                tooltip={
                  isAllMode
                    ? `${sourceCoverage.wos} of ${sourceCoverage.total} faculty have WoS`
                    : null
                }
              />
              <SourceCheckbox
                label="Google Scholar"
                warning="⚠ uses SerpAPI credits"
                checked={selectedSources.includes("google_scholar")}
                disabled={!sourceAvailability.google_scholar}
                onChange={(checked) =>
                  setSelectedSources((prev) =>
                    checked
                      ? [...new Set([...prev, "google_scholar"])]
                      : prev.filter((s) => s !== "google_scholar"),
                  )
                }
                tooltip={
                  isAllMode
                    ? `${sourceCoverage.google_scholar} of ${sourceCoverage.total} faculty have GS`
                    : null
                }
              />
            </div>
          </div>
        )}

        {/* "New papers" banner + toggle */}
        {newCount > 0 && (
          <div
            className="card"
            style={{
              padding: "10px 14px",
              marginBottom: "var(--space-4)",
              display: "flex",
              alignItems: "center",
              gap: 12,
              background: "#ECFDF5",
              border: "1px solid #A7F3D0",
            }}
          >
            <span style={{ fontSize: 18 }}>✨</span>
            <span style={{ fontSize: 13, color: "#047857", fontWeight: 500 }}>
              {newCount} paper{newCount === 1 ? "" : "s"} added in the last 24
              hours
            </span>
            <div className="spacer" />
            <label
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                fontSize: 13,
                color: "#047857",
                cursor: "pointer",
              }}
            >
              <input
                type="checkbox"
                checked={showOnlyNew}
                onChange={(e) => setShowOnlyNew(e.target.checked)}
              />
              Show only new
            </label>
          </div>
        )}

        {/* Filters — desktop grid */}
        <div
          className="papers-filters-desktop card"
          style={{ padding: "var(--space-4)", marginBottom: "var(--space-4)" }}
        >
          <div className="row" style={{ marginBottom: "var(--space-3)" }}>
            <h3 style={{ fontSize: 14 }}>Filters</h3>
            {activeFilterCount > 0 && (
              <span className="badge badge-neutral" style={{ marginLeft: 8 }}>
                {activeFilterCount} active
              </span>
            )}
            <div className="spacer" />
            {isAllMode && (
              <button
                type="button"
                className={`btn btn-sm ${groupByPublication ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setGroupByPublication(v => !v)}
                style={{ marginRight: 8 }}
                title="Collapse multiple faculty rows for the same paper into one row"
              >
                {groupByPublication ? "Grouped by Paper ✓" : "Group by Paper"}
              </button>
            )}
            <button
              className="btn btn-ghost btn-sm"
              onClick={clearFilters}
              disabled={activeFilterCount === 0 && !showOnlyNew}
            >
              Clear all
            </button>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: "var(--space-3)",
            }}
          >
            <MultiSelect
              label="Year"
              options={yearOptions.map((y) => ({
                value: String(y),
                label: String(y),
              }))}
              value={filters.year}
              onChange={(v) => setFilters((f) => ({ ...f, year: v }))}
              placeholder="All"
            />

            <div>
              <label style={labelStyle}>Month</label>
              <select
                className="input"
                value={filters.month}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, month: e.target.value }))
                }
              >
                <option value="">All</option>
                {MONTHS.map((m, i) => (
                  <option key={m} value={i + 1}>
                    {m}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label style={labelStyle}>From date</label>
              <input
                type="date"
                className="input"
                value={filters.dateFrom}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, dateFrom: e.target.value }))
                }
              />
            </div>

            <div>
              <label style={labelStyle}>To date</label>
              <input
                type="date"
                className="input"
                value={filters.dateTo}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, dateTo: e.target.value }))
                }
              />
            </div>

            <div>
              <label style={labelStyle}>DOI</label>
              <select
                className="input"
                value={filters.doi}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, doi: e.target.value }))
                }
              >
                <option value="all">All</option>
                <option value="has">Has DOI</option>
                <option value="none">No DOI</option>
              </select>
            </div>

            <MultiSelect
              label="Work Type"
              options={workTypeOptions.map((t) => ({ value: t, label: t }))}
              value={filters.workType}
              onChange={(v) => setFilters((f) => ({ ...f, workType: v }))}
              placeholder="All"
            />

            <MultiSelect
              label="Source"
              options={sourceOptions.map((s) => ({ value: s, label: s }))}
              value={filters.source}
              onChange={(v) => setFilters((f) => ({ ...f, source: v }))}
              placeholder="All"
            />

            <MultiSelect
              label="Quartile"
              options={[
                { value: "Q1", label: "Q1" },
                { value: "Q2", label: "Q2" },
                { value: "Q3", label: "Q3" },
                { value: "Q4", label: "Q4" },
                { value: "unknown", label: "Unknown" },
              ]}
              value={filters.quartile}
              onChange={(v) => setFilters((f) => ({ ...f, quartile: v }))}
              placeholder="All"
            />

            <div>
              <label style={labelStyle}>Joint Publication</label>
              <select
                className="input"
                value={filters.joint}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, joint: e.target.value }))
                }
              >
                <option value="">All</option>
                <option value="any">Any joint (2+ authors)</option>
                <option value="internal">Internal (Raisoni only)</option>
                <option value="external">External (other institutions)</option>
                <option value="none">Not joint (single author)</option>
                <option value="unknown">Unknown (no author data)</option>
              </select>
            </div>

            <div style={{ gridColumn: "span 2", minWidth: 240 }}>
              <label style={labelStyle}>
                Search title / faculty / authors / DOI
              </label>
              <input
                className="input"
                placeholder="e.g. deep learning"
                value={filters.query}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, query: e.target.value }))
                }
              />
            </div>
          </div>
        </div>

        {/* Filters — mobile trigger */}
        <button
          className="filters-mobile-trigger btn btn-secondary"
          onClick={() => setFiltersDrawerOpen(true)}
          style={{ marginBottom: "var(--space-4)", padding: "10px 14px" }}
        >
          <span>🔍 Filters</span>
          {activeFilterCount > 0 && (
            <span
              className="badge"
              style={{
                background: "var(--accent)",
                color: "#fff",
                marginLeft: 8,
              }}
            >
              {activeFilterCount}
            </span>
          )}
        </button>

        {/* Filters — mobile drawer */}
        <FiltersDrawer
          open={filtersDrawerOpen}
          onClose={() => setFiltersDrawerOpen(false)}
          onClear={clearFilters}
          activeCount={activeFilterCount}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "var(--space-4)",
            }}
          >
            <MultiSelect
              label="Year"
              options={yearOptions.map((y) => ({
                value: String(y),
                label: String(y),
              }))}
              value={filters.year}
              onChange={(v) => setFilters((f) => ({ ...f, year: v }))}
              placeholder="All"
            />

            <div>
              <label style={labelStyle}>Month</label>
              <select
                className="input"
                value={filters.month}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, month: e.target.value }))
                }
              >
                <option value="">All</option>
                {MONTHS.map((m, i) => (
                  <option key={m} value={i + 1}>
                    {m}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label style={labelStyle}>From date</label>
              <input
                type="date"
                className="input"
                value={filters.dateFrom}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, dateFrom: e.target.value }))
                }
              />
            </div>

            <div>
              <label style={labelStyle}>To date</label>
              <input
                type="date"
                className="input"
                value={filters.dateTo}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, dateTo: e.target.value }))
                }
              />
            </div>

            <MultiSelect
              label="Work Type"
              options={workTypeOptions.map((t) => ({ value: t, label: t }))}
              value={filters.workType}
              onChange={(v) => setFilters((f) => ({ ...f, workType: v }))}
              placeholder="All"
            />

            <MultiSelect
              label="Source"
              options={sourceOptions.map((s) => ({ value: s, label: s }))}
              value={filters.source}
              onChange={(v) => setFilters((f) => ({ ...f, source: v }))}
              placeholder="All"
            />

            <MultiSelect
              label="Quartile"
              options={[
                { value: "Q1", label: "Q1" },
                { value: "Q2", label: "Q2" },
                { value: "Q3", label: "Q3" },
                { value: "Q4", label: "Q4" },
                { value: "unknown", label: "Unknown" },
              ]}
              value={filters.quartile}
              onChange={(v) => setFilters((f) => ({ ...f, quartile: v }))}
              placeholder="All"
            />

            <div>
              <label style={labelStyle}>Joint Publication</label>
              <select
                className="input"
                value={filters.joint}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, joint: e.target.value }))
                }
              >
                <option value="">All</option>
                <option value="any">Any joint (2+ authors)</option>
                <option value="internal">Internal (Raisoni only)</option>
                <option value="external">External (other institutions)</option>
                <option value="none">Not joint (single author)</option>
                <option value="unknown">Unknown (no author data)</option>
              </select>
            </div>

            <div>
              <label style={labelStyle}>
                Search title / faculty / authors / DOI
              </label>
              <input
                className="input"
                placeholder="e.g. deep learning"
                value={filters.query}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, query: e.target.value }))
                }
              />
            </div>
          </div>
        </FiltersDrawer>

        {/* Meta row */}
        {isAllMode ? (
          <div
            className="row"
            style={{
              marginBottom: "var(--space-3)",
              gap: 10,
              color: "var(--text-secondary)",
              fontSize: 13,
              flexWrap: "wrap",
            }}
          >
            <span>
              {groupByPublication ? (
                <>
                  Showing <strong>{filteredPapers.length}</strong> multi-faculty paper
                  {filteredPapers.length === 1 ? "" : "s"} (
                  <strong>{filteredPapers.reduce((sum, p) => sum + (p.faculty_count || 1), 0)}</strong>{" "}
                  faculty links) across all faculty
                </>
              ) : (
                <>
                  Showing <strong>{filteredPapers.length}</strong> of{" "}
                  {papers.length} papers across all faculty
                </>
              )}
            </span>
            <span style={{ color: "var(--text-tertiary)" }}>·</span>
            <span>
              Single:{" "}
              <strong>{papers.filter((p) => p.is_single_author).length}</strong>
              {" · "}
              Internal:{" "}
              <strong>
                {papers.filter((p) => p.is_internal_joint).length}
              </strong>
              {" · "}
              External:{" "}
              <strong>
                {papers.filter((p) => p.is_external_joint).length}
              </strong>
              {papers.some((p) => p.has_no_authors) && (
                <>
                  {" · "}
                  Unknown:{" "}
                  <strong>
                    {papers.filter((p) => p.has_no_authors).length}
                  </strong>
                </>
              )}
            </span>
            {isAdmin && activeFilterCount > 0 && filteredPapers.length > 0 && (
              <>
                <span style={{ color: "var(--text-tertiary)" }}>·</span>
                <button
                  type="button"
                  onClick={() => !groupByPublication && setConfirmDeleteFiltered(true)}
                  disabled={groupByPublication}
                  style={{
                    background: "transparent",
                    border: "none",
                    color: groupByPublication ? "var(--text-tertiary)" : "var(--error)",
                    fontSize: 13,
                    fontWeight: 500,
                    cursor: groupByPublication ? "not-allowed" : "pointer",
                    padding: 0,
                    textDecoration: "underline",
                  }}
                  title={
                    groupByPublication
                      ? "Turn off Group by Paper to delete"
                      : "Permanently delete the papers matching your current filters"
                  }
                >
                  Delete filtered ({filteredPapers.length})
                </button>
              </>
            )}
          </div>
        ) : (
          selectedFaculty && (
            <div
              className="row"
              style={{
                marginBottom: "var(--space-3)",
                gap: 10,
                color: "var(--text-secondary)",
                fontSize: 13,
                flexWrap: "wrap",
              }}
            >
              <span>
                Showing <strong>{filteredPapers.length}</strong> of{" "}
                {papers.length}
              </span>
              {selectedFaculty.papers_fetched_at && (
                <>
                  <span style={{ color: "var(--text-tertiary)" }}>·</span>
                  <span>
                    Updated {timeAgo(selectedFaculty.papers_fetched_at)}
                  </span>
                </>
              )}
              <span style={{ color: "var(--text-tertiary)" }}>·</span>
              <span>
                ORCID:{" "}
                {selectedFaculty.orcid_id ? (
                  <a
                    href={`https://orcid.org/${selectedFaculty.orcid_id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ color: "var(--accent)" }}
                  >
                    {selectedFaculty.orcid_id}
                  </a>
                ) : (
                  <span style={{ color: "var(--error)" }}>not linked</span>
                )}
              </span>
              {isAdmin &&
                activeFilterCount > 0 &&
                filteredPapers.length > 0 && (
                  <>
                    <span style={{ color: "var(--text-tertiary)" }}>·</span>
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteFiltered(true)}
                      style={{
                        background: "transparent",
                        border: "none",
                        color: "var(--error)",
                        fontSize: 13,
                        fontWeight: 500,
                        cursor: "pointer",
                        padding: 0,
                        textDecoration: "underline",
                      }}
                      title="Permanently delete the papers matching your current filters"
                    >
                      Delete filtered ({filteredPapers.length})
                    </button>
                  </>
                )}
            </div>
          )
        )}

        {/* Table */}
        {loadingPapers ? (
          <div
            className="card"
            style={{ padding: "var(--space-10)", textAlign: "center" }}
          >
            <div
              className="spinner"
              style={{ color: "var(--accent)", margin: "0 auto 12px" }}
            />
            Loading papers…
          </div>
        ) : papers.length === 0 ? (
          <EmptyState
            isAdmin={isAdmin && !isAllMode}
            onFetch={handleFetchClick}
            hasOrcid={!!selectedFaculty?.orcid_id}
          />
        ) : filteredPapers.length === 0 ? (
          <div
            className="card"
            style={{
              padding: "var(--space-10)",
              textAlign: "center",
              color: "var(--text-secondary)",
            }}
          >
            No papers match your filters.
            <div style={{ marginTop: 12 }}>
              <button
                className="btn btn-secondary btn-sm"
                onClick={clearFilters}
              >
                Clear filters
              </button>
            </div>
          </div>
        ) : isAllMode && groupByPublication ? (
          /* ===== SEPARATE TABLE: GROUPED BY PAPER ===== */
          <div
            className="card"
            style={{ padding: "var(--space-4)", marginBottom: "var(--space-4)" }}
          >
            <div
              className="row"
              style={{
                marginBottom: "var(--space-3)",
                alignItems: "center",
                gap: 10,
              }}
            >
              <h3 style={{ fontSize: 15, margin: 0 }}>
                Grouped by Paper — Unique Publications
              </h3>
              <span className="badge badge-neutral">
                {filteredPapers.length} grouped paper{filteredPapers.length === 1 ? "" : "s"} ·{" "}
                {filteredPapers.reduce((s, p) => s + (p.faculty_count || 1), 0)} faculty links
              </span>
              <div className="spacer" />
              <span style={{ fontSize: 12, color: "var(--text-tertiary)" }}>
                Co-authored papers appear once with all faculty names combined
              </span>
            </div>

            <div className="papers-table-wrap">
              <PapersTable
                papers={paginatedPapers}
                visible={visible}
                sortBy={sortBy}
                sortDir={sortDir}
                onSort={handleSort}
                onTitleClick={setPreviewPaper}
                startIndex={(safePage - 1) * pageSize}
                grouped
              />
            </div>

            <div className="papers-cards-wrap">
              {paginatedPapers.map((p, idx) => (
                <PaperMobileCard
                  key={idx}
                  paper={p}
                  index={(safePage - 1) * pageSize + idx}
                  onTitleClick={setPreviewPaper}
                />
              ))}
            </div>

            {/* Pagination Controls */}
            <div className="flex items-center justify-between" style={{ marginTop: "var(--space-4)", padding: "0 var(--space-2)", display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)' }}>
                <span>Rows per page:</span>
                <select
                  className="input"
                  style={{ padding: "4px 8px", width: "auto", minWidth: 70 }}
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                >
                  <option value={10}>10</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                </select>
              </div>
              
              <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontSize: 13 }}>
                <span style={{ color: 'var(--text-secondary)' }}>
                  {totalFilteredCount === 0 ? 0 : (safePage - 1) * pageSize + 1}–{Math.min(safePage * pageSize, totalFilteredCount)} of {totalFilteredCount}
                </span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                    disabled={safePage === 1}
                  >
                    Previous
                  </button>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                    disabled={safePage === totalPages}
                  >
                    Next
                  </button>
                </div>
              </div>
            </div>
          </div>
        ) : (
          /* ===== ORIGINAL TABLE: FACULTY LINKS ===== */
          <>
            <div className="papers-table-wrap">
              <PapersTable
                papers={paginatedPapers}
                visible={visible}
                sortBy={sortBy}
                sortDir={sortDir}
                onSort={handleSort}
                onTitleClick={setPreviewPaper}
                startIndex={(safePage - 1) * pageSize}
              />
            </div>

            <div className="papers-cards-wrap">
              {paginatedPapers.map((p, idx) => (
                <PaperMobileCard
                  key={idx}
                  paper={p}
                  index={(safePage - 1) * pageSize + idx}
                  onTitleClick={setPreviewPaper}
                />
              ))}
            </div>

            {/* Pagination Controls */}
            <div className="flex items-center justify-between" style={{ marginTop: "var(--space-4)", padding: "0 var(--space-2)", display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)' }}>
                <span>Rows per page:</span>
                <select
                  className="input"
                  style={{ padding: "4px 8px", width: "auto", minWidth: 70 }}
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                >
                  <option value={10}>10</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                </select>
              </div>
              
              <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontSize: 13 }}>
                <span style={{ color: 'var(--text-secondary)' }}>
                  {totalFilteredCount === 0 ? 0 : (safePage - 1) * pageSize + 1}–{Math.min(safePage * pageSize, totalFilteredCount)} of {totalFilteredCount}
                </span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                    disabled={safePage === 1}
                  >
                    Previous
                  </button>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                    disabled={safePage === totalPages}
                  >
                    Next
                  </button>
                </div>
              </div>
            </div>
          </>
        )}
      </main>

      {confirmRefresh && selectedFaculty && (
        <ConfirmRefreshModal
          facultyName={selectedFaculty.name}
          fetchedAt={selectedFaculty.papers_fetched_at}
          onCancel={() => setConfirmRefresh(false)}
          onConfirm={() => doFetch(true)}
        />
      )}

      {confirmFetchAll && (
        <ConfirmFetchAllModal
          facultyCount={facultyList.length}
          sources={selectedSources}
          onCancel={() => setConfirmFetchAll(false)}
          onConfirm={doFetchAll}
        />
      )}

      {previewPaper && (
        <PaperDetailModal
          paper={previewPaper}
          onClose={() => setPreviewPaper(null)}
        />
      )}

      {showIeeeModal && (
        <IeeeDownloadModal
          paperCount={filteredPapers.length}
          facultyCount={
            isAllMode
              ? new Set(filteredPapers.map((p) => p.faculty_id)).size
              : 1
          }
          filters={buildActiveFilters()}
          onConfirm={handleIeeeDownload}
          onCancel={() => setShowIeeeModal(false)}
        />
      )}

      {confirmDeleteFaculty && selectedFaculty && (
        <ConfirmDeleteModal
          title="Delete all papers?"
          itemLabel={`${selectedFaculty.name} · ${papers.length} paper${papers.length === 1 ? "" : "s"}`}
          warning="This will permanently remove these papers from the database. They can be re-fetched from sources later. Metrics and notification history will NOT be affected."
          confirmWord="DELETE"
          confirmLabel="Delete papers"
          onConfirm={handleDeleteFacultyPapers}
          onCancel={() => setConfirmDeleteFaculty(false)}
        />
      )}

      {confirmDeleteFiltered && (
        <ConfirmDeleteModal
          title="Delete filtered papers?"
          itemLabel={
            isAllMode
              ? `${filteredPapers.length} paper${filteredPapers.length === 1 ? "" : "s"} across all faculty`
              : `${filteredPapers.length} paper${filteredPapers.length === 1 ? "" : "s"} from ${selectedFaculty?.name || "this faculty"}`
          }
          warning="This will permanently remove the papers matching your current filters. Metrics and notification history will NOT be affected."
          confirmWord="DELETE"
          confirmLabel="Delete filtered"
          onConfirm={handleDeleteFiltered}
          onCancel={() => setConfirmDeleteFiltered(false)}
        />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Table
// ---------------------------------------------------------------------------
function PapersTable({
  papers,
  visible,
  sortBy,
  sortDir,
  onSort,
  onTitleClick,
  startIndex = 0,
  grouped = false,
}) {
  const show = (key) => visible.includes(key);

  const stickySr = {
    position: "sticky",
    left: 0,
    zIndex: 10,
    backgroundColor: "var(--bg-surface)",
    borderRight: "1px solid var(--border)",
  };
  
  const stickyFaculty = {
    position: "sticky",
    left: 50, 
    zIndex: 10,
    backgroundColor: "var(--bg-surface)",
    borderRight: "1px solid var(--border)",
  };

  const stickyHeaderSr = { ...stickySr, zIndex: 21, backgroundColor: "var(--bg-subtle)" };
  const stickyHeaderFaculty = { ...stickyFaculty, zIndex: 21, backgroundColor: "var(--bg-subtle)" };

  const sortIndicator = (key) =>
    sortBy === key ? (sortDir === "asc" ? " ↑" : " ↓") : "";

  return (
    <div 
      className="card" 
      style={{ 
        padding: 0, 
        height: "65vh", 
        maxHeight: "65vh",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden"
      }}
    >
      <div style={{ flex: 1, overflowY: "auto", overflowX: "auto" }}>
        <table style={{ ...styles.table, minWidth: "max-content" }}>
          <thead style={{ position: "sticky", top: 0, zIndex: 20, backgroundColor: "var(--bg-subtle)" }}>
            <tr>
              {show("sr") && <th style={{ ...styles.th, width: 50, ...stickyHeaderSr }}>Sr</th>}
              {show("faculty") && (
                <th
                  style={{ ...styles.th, minWidth: 220, cursor: "pointer", ...stickyHeaderFaculty }}
                  onClick={() => onSort("faculty")}
                >
                  {grouped ? "Faculty (Co-Authors)" : "Faculty"}{sortIndicator("faculty")}
                </th>
              )}
              {show("title") && (
                <th
                  style={{ ...styles.th, cursor: "pointer" }}
                  onClick={() => onSort("title")}
                >
                  Title{sortIndicator("title")}
                </th>
              )}
              {show("year") && (
                <th
                  style={{ ...styles.th, width: 70, cursor: "pointer" }}
                  onClick={() => onSort("year")}
                >
                  Year{sortIndicator("year")}
                </th>
              )}
              {show("date") && (
                <th
                  style={{ ...styles.th, width: 100, cursor: "pointer" }}
                  onClick={() => onSort("date")}
                >
                  Date{sortIndicator("date")}
                </th>
              )}
              {show("authors") && (
                <th style={{ ...styles.th, minWidth: 200 }}>Authors</th>
              )}
              {show("contributors") && (
                <th style={{ ...styles.th, minWidth: 220 }}>Contributors</th>
              )}
              {show("source") && (
                <th style={{ ...styles.th, width: 100 }}>Source</th>
              )}
              {show("work_type") && (
                <th style={{ ...styles.th, width: 160 }}>Work Type</th>
              )}
              {show("journal") && (
                <th style={{ ...styles.th, minWidth: 180 }}>Journal</th>
              )}
              {show("quartile") && (
                <th style={{ ...styles.th, width: 110 }}>
                  Quartile{" "}
                  <span
                    style={{
                      fontSize: 8,
                      fontWeight: 600,
                      background: "var(--accent)",
                      color: "#fff",
                      padding: "1px 4px",
                      borderRadius: 2,
                      letterSpacing: "0.03em",
                      verticalAlign: "middle",
                    }}
                  >
                    BETA
                  </span>
                </th>
              )}
              {show("joint") && (
                <th style={{ ...styles.th, width: 100 }}>Joint</th>
              )}
              {show("doi") && (
                <th style={{ ...styles.th, minWidth: 180 }}>DOI</th>
              )}
              {show("issn") && (
                <th style={{ ...styles.th, width: 120 }}>ISSN</th>
              )}
              {show("isbn") && (
                <th style={{ ...styles.th, width: 140 }}>ISBN</th>
              )}
              {show("wos_uid") && (
                <th style={{ ...styles.th, width: 140 }}>WOS UID</th>
              )}
              {show("url") && <th style={{ ...styles.th, width: 60 }}></th>}
            </tr>
          </thead>
          <tbody>
            {papers.map((p, idx) => {
              const isNew = !!p.__isNew;

              return (
                <tr
                  key={idx}
                  style={styles.tr}
                  className={isNew ? "paper-row-new" : ""}
                >
                  {show("sr") && (
                    <td style={{ ...styles.td, color: "var(--text-tertiary)", ...stickySr }}>
                      {startIndex + idx + 1}
                    </td>
                  )}
                  {show("faculty") && (
                    <td style={{ ...styles.td, fontSize: 12, fontWeight: 500, ...stickyFaculty }}>
                      {p.faculties ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                          {p.faculties.map((f) => (
                            <span key={f.id || f.name}>{f.name}</span>
                          ))}
                          {p.faculty_count > 1 && (
                            <span
                              className="badge badge-neutral"
                              style={{ width: "fit-content" }}
                              title={`${p.faculty_count} faculty co-authors`}
                            >
                              {p.faculty_count} faculty
                            </span>
                          )}
                        </div>
                      ) : (
                        p.faculty_name || "—"
                      )}
                    </td>
                  )}
                  {show("title") && (
                    <td style={{ ...styles.td, minWidth: 250, maxWidth: 350 }}>
                      <button
                        type="button"
                        onClick={() => onTitleClick?.(p)}
                        style={{
                          background: "transparent",
                          border: "none",
                          padding: 0,
                          textAlign: "left",
                          font: "inherit",
                          fontWeight: 500,
                          color: "var(--accent)",
                          cursor: "pointer",
                          lineHeight: 1.4,
                          display: "-webkit-box",
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: "vertical",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.textDecoration = "underline";
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.textDecoration = "none";
                        }}
                        title={p.title}
                      >
                        {p.title || "—"}
                      </button>
                      {isNew && (
                        <span
                          className="badge"
                          style={{
                            marginTop: 4,
                            background: "#A7F3D0",
                            color: "#047857",
                            fontSize: 10,
                          }}
                        >
                          NEW
                        </span>
                      )}
                    </td>
                  )}
                  {show("year") && <td style={styles.td}>{p.year ?? "—"}</td>}
                  {show("date") && <td style={styles.td}>{p.date ?? "—"}</td>}
                  {show("authors") && (
                    <td style={{ ...styles.td, fontSize: 12 }}>
                      {p.authors?.length
                        ? p.authors.slice(0, 4).join(", ") +
                          (p.authors.length > 4
                            ? ` +${p.authors.length - 4}`
                            : "")
                        : "—"}
                    </td>
                  )}
                  {show("contributors") && (
                    <td style={{ ...styles.td, fontSize: 12 }}>
                      {p.contributors?.length
                        ? p.contributors.slice(0, 3).join(", ") +
                          (p.contributors.length > 3
                            ? ` +${p.contributors.length - 3}`
                            : "")
                        : "—"}
                    </td>
                  )}
                  {show("source") && (
                    <td style={styles.td}>
                      <div
                        style={{ display: "flex", flexWrap: "wrap", gap: 4 }}
                      >
                        {(p.sources || (p.source ? [p.source] : [])).map(
                          (s) => (
                            <span key={s} className="badge badge-neutral">
                              {s}
                            </span>
                          ),
                        )}
                      </div>
                    </td>
                  )}
                  {show("work_type") && (
                    <td style={styles.td}>
                      {p.work_type ? (
                        <span className="badge badge-neutral">
                          {p.work_type}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                  )}
                  {show("journal") && (
                    <td style={{ ...styles.td, fontSize: 12 }}>
                      {p.journal || "—"}
                    </td>
                  )}
                  {show("quartile") && (
                    <td style={styles.td}>
                      <QuartileBadge quartile={p.quartile} />
                    </td>
                  )}
                  {show("joint") && (
                    <td style={styles.td}>
                      <JointBadge paper={p} />
                    </td>
                  )}
                  {show("doi") && (
                    <td style={{ ...styles.td, fontSize: 12 }}>
                      {p.doi ? (
                        <a
                          href={`https://doi.org/${p.doi}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{
                            color: "var(--accent)",
                            fontFamily: "var(--font-mono)",
                          }}
                        >
                          {p.doi}
                        </a>
                      ) : (
                        <span style={{ color: "var(--text-tertiary)" }}>—</span>
                      )}
                    </td>
                  )}
                  {show("issn") && (
                    <td
                      style={{
                        ...styles.td,
                        fontSize: 12,
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      {p.issn?.length ? p.issn.join(", ") : "—"}
                    </td>
                  )}
                  {show("isbn") && (
                    <td
                      style={{
                        ...styles.td,
                        fontSize: 12,
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      {p.isbn?.length ? p.isbn.join(", ") : "—"}
                    </td>
                  )}
                  {show("wos_uid") && (
                    <td
                      style={{
                        ...styles.td,
                        fontSize: 12,
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      {p.wos_uid || "—"}
                    </td>
                  )}
                  {show("url") && (
                    <td style={styles.td}>
                      {p.source_url && (
                        <a
                          href={p.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{
                            color: "var(--accent)",
                            fontSize: 12,
                            textDecoration: "none",
                          }}
                          title="Open source record"
                        >
                          ↗
                        </a>
                      )}
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
          </table>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Empty / Modals / Utilities
// ---------------------------------------------------------------------------
function EmptyState({ isAdmin, onFetch, hasOrcid }) {
  return (
    <div
      className="card"
      style={{
        padding: "var(--space-10)",
        textAlign: "center",
        color: "var(--text-secondary)",
      }}
    >
      <div style={{ fontSize: 40, marginBottom: 12 }}>📄</div>
      <h3 style={{ marginBottom: 6 }}>No papers stored yet</h3>
      {!hasOrcid ? (
        <p style={{ fontSize: 13, marginBottom: 16 }}>
          This faculty has no ORCID configured. Add one in the Faculty edit
          modal.
        </p>
      ) : isAdmin ? (
        <>
          <p style={{ fontSize: 13, marginBottom: 16 }}>
            Fetch their publications from ORCID to get started.
          </p>
          <button className="btn btn-primary" onClick={onFetch}>
            Fetch papers
          </button>
        </>
      ) : (
        <p style={{ fontSize: 13 }}>
          Select a faculty from the dropdown to view papers.
        </p>
      )}
    </div>
  );
}

function ConfirmRefreshModal({ facultyName, fetchedAt, onCancel, onConfirm }) {
  const [busy, setBusy] = useState(false);
  return (
    <div style={backdropStyle} onClick={onCancel}>
      <div
        style={{ ...modalStyle, maxWidth: 440 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Refresh papers?</h2>
        <p style={{ color: "var(--text-secondary)", marginBottom: 4 }}>
          <strong>{facultyName}</strong> was last fetched{" "}
          <strong>{timeAgo(fetchedAt)}</strong>.
        </p>
        <p
          style={{
            color: "var(--text-tertiary)",
            fontSize: 12,
            marginBottom: 20,
          }}
        >
          Refreshing bypasses the 24h cache. ORCID has no rate limit, so this is
          safe.
        </p>
        <div className="row" style={{ gap: 8 }}>
          <button
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={busy}
          >
            Cancel
          </button>
          <div className="spacer" />
          <button
            className="btn btn-primary"
            onClick={async () => {
              setBusy(true);
              try {
                await onConfirm();
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            {busy ? (
              <>
                <span className="spinner" /> Refreshing…
              </>
            ) : (
              "Refresh anyway"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

function ConfirmFetchAllModal({ facultyCount, sources, onCancel, onConfirm }) {
  const [busy, setBusy] = useState(false);
  const sourceList = sources.length ? sources.join(", ") : "orcid";
  const hasWos = sources.includes("wos");
  const hasGs = sources.includes("google_scholar");

  return (
    <div style={backdropStyle} onClick={onCancel}>
      <div
        style={{ ...modalStyle, maxWidth: 480 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Fetch papers for all faculty?</h2>
        <p style={{ color: "var(--text-secondary)", marginBottom: 8 }}>
          This will fetch papers for <strong>{facultyCount}</strong> faculty
          using these sources:
        </p>
        <p
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: 13,
            background: "var(--bg-subtle)",
            padding: "8px 12px",
            borderRadius: "var(--radius)",
            marginBottom: 16,
          }}
        >
          {sourceList}
        </p>

        {(hasWos || hasGs) && (
          <div
            style={{
              padding: "10px 12px",
              background: "var(--warning-bg)",
              color: "#B45309",
              borderRadius: "var(--radius)",
              fontSize: 12,
              border: "1px solid #FDE68A",
              marginBottom: 16,
            }}
          >
            <strong>Warning:</strong> This may consume:
            {hasWos && (
              <div>
                · Up to <strong>~34 Web of Science requests</strong>
              </div>
            )}
            {hasGs && (
              <div>
                · Up to <strong>~85 SerpAPI credits</strong>
              </div>
            )}
          </div>
        )}

        <p
          style={{
            color: "var(--text-tertiary)",
            fontSize: 12,
            marginBottom: 20,
          }}
        >
          This may take <strong>2–5 minutes</strong>. Keep this tab open.
        </p>

        <div className="row" style={{ gap: 8 }}>
          <button
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={busy}
          >
            Cancel
          </button>
          <div className="spacer" />
          <button
            className="btn btn-primary"
            onClick={async () => {
              setBusy(true);
              try {
                await onConfirm();
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            {busy ? (
              <>
                <span className="spinner" /> Starting…
              </>
            ) : (
              "Start"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

function timeAgo(isoString) {
  if (!isoString) return "";
  try {
    const then = new Date(isoString).getTime();
    const now = Date.now();
    const diff = Math.max(0, now - then);
    const s = Math.floor(diff / 1000);
    if (s < 60) return "just now";
    const m = Math.floor(s / 60);
    if (m < 60) return `${m}m ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h}h ago`;
    const d = Math.floor(h / 24);
    if (d < 30) return `${d}d ago`;
    return `${Math.floor(d / 30)}mo ago`;
  } catch {
    return "";
  }
}

function isRecent(isoString) {
  try {
    const then = new Date(isoString).getTime();
    return Date.now() - then < 24 * 60 * 60 * 1000;
  } catch {
    return false;
  }
}

function SourceCheckbox({
  label,
  warning,
  checked,
  disabled,
  onChange,
  tooltip,
}) {
  return (
    <label
      title={tooltip || ""}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 8,
        fontSize: 13,
        color: disabled ? "var(--text-tertiary)" : "var(--text-primary)",
        cursor: disabled ? "not-allowed" : "pointer",
      }}
    >
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span>{label}</span>
      {warning && (
        <span
          style={{ fontSize: 10, color: "var(--warning)", fontWeight: 500 }}
        >
          {warning}
        </span>
      )}
    </label>
  );
}

function QuartileBadge({ quartile }) {
  if (!quartile || !["Q1", "Q2", "Q3", "Q4"].includes(quartile)) {
    return (
      <span style={{ color: "var(--text-tertiary)", fontSize: 12 }}>—</span>
    );
  }

  const palette = {
    Q1: { bg: "#D1FAE5", fg: "#047857", label: "Q1" },
    Q2: { bg: "#DBEAFE", fg: "#1E40AF", label: "Q2" },
    Q3: { bg: "#FEF3C7", fg: "#B45309", label: "Q3" },
    Q4: { bg: "#F3F4F6", fg: "#6B7280", label: "Q4" },
  }[quartile];

  return (
    <span
      style={{
        display: "inline-block",
        padding: "2px 8px",
        borderRadius: 6,
        fontSize: 11,
        fontWeight: 600,
        background: palette.bg,
        color: palette.fg,
      }}
    >
      {palette.label}
    </span>
  );
}

function JointBadge({ paper }) {
  if (paper.has_no_authors) {
    return (
      <span
        title="Source returned no author metadata for this paper"
        style={{
          display: "inline-block",
          padding: "2px 8px",
          borderRadius: 6,
          fontSize: 11,
          fontWeight: 600,
          background: "#FEF3C7",
          color: "#B45309",
          cursor: "help",
        }}
      >
        Unknown
      </span>
    );
  }

  if (paper.is_single_author) {
    return (
      <span style={{ color: "var(--text-tertiary)", fontSize: 12 }}>
        Single
      </span>
    );
  }

  if (paper.is_external_joint) {
    const names = paper.external_authors || [];
    const preview = names.slice(0, 5).join(", ");
    const more = names.length > 5 ? ` +${names.length - 5} more` : "";
    const tooltip = names.length
      ? `External author${names.length === 1 ? "" : "s"}: ${preview}${more}`
      : "External co-authors";
    return (
      <span
        title={tooltip}
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 4,
          padding: "2px 8px",
          borderRadius: 6,
          fontSize: 11,
          fontWeight: 600,
          background: "#D1FAE5",
          color: "#047857",
          cursor: "help",
        }}
      >
        External
      </span>
    );
  }

  if (paper.is_internal_joint) {
    const names = paper.matched_faculty || [];
    const tooltip = names.length
      ? `All authors are Raisoni faculty: ${names.join(", ")}`
      : "Internal co-authorship";
    return (
      <span
        title={tooltip}
        style={{
          display: "inline-block",
          padding: "2px 8px",
          borderRadius: 6,
          fontSize: 11,
          fontWeight: 600,
          background: "#DBEAFE",
          color: "#1E40AF",
          cursor: "help",
        }}
      >
        Internal
      </span>
    );
  }

  return (
    <span
      style={{
        display: "inline-block",
        padding: "2px 8px",
        borderRadius: 6,
        fontSize: 11,
        fontWeight: 600,
        background: "#F3F4F6",
        color: "#6B7280",
      }}
    >
      Joint
    </span>
  );
}

// ---------------------------------------------------------------------------
// Styles
// ---------------------------------------------------------------------------
const styles = {
  table: { width: "100%", borderCollapse: "collapse", fontSize: 13 },
  th: {
    padding: "10px 12px",
    textAlign: "left",
    fontWeight: 600,
    fontSize: 12,
    color: "var(--text-secondary)",
    background: "var(--bg-subtle)",
    borderBottom: "1px solid var(--border)",
    whiteSpace: "nowrap",
    userSelect: "none",
  },
  tr: { borderBottom: "1px solid var(--border)" },
  td: { padding: "12px", verticalAlign: "top" },
};

const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-secondary)",
};

const backdropStyle = {
  position: "fixed",
  inset: 0,
  background: "rgba(17, 24, 39, 0.4)",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  zIndex: 1000,
  padding: "var(--space-4)",
};

const modalStyle = {
  background: "var(--bg-surface)",
  borderRadius: "var(--radius-lg)",
  boxShadow: "var(--shadow-lg)",
  padding: "var(--space-6)",
  width: "100%",
};