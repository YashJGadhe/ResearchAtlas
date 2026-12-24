import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { facultyApi } from "../api/facultyApi.js";

export default function AnalyticsModal({ faculty, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await facultyApi.getAnalytics(faculty.id);
        if (!cancelled) setData(res);
      } catch (err) {
        if (!cancelled) {
          setError(err?.response?.data?.detail || "Failed to load analytics.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [faculty.id]);

  return (
    <div style={backdropStyle} onClick={onClose}>
      <div
        style={{ ...modalStyle, maxWidth: 820 }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="row" style={{ marginBottom: "var(--space-4)" }}>
          <div>
            <h2 style={{ marginBottom: 4 }}>{faculty.name}</h2>
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Year-wise research analytics
            </p>
          </div>
          <div className="spacer" />
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            ×
          </button>
        </div>

        {loading ? (
          <div style={{ padding: 60, textAlign: "center" }}>
            <div
              className="spinner"
              style={{ color: "var(--accent)", margin: "0 auto 12px" }}
            />
            Loading analytics…
          </div>
        ) : error ? (
          <div style={errorStyle}>{error}</div>
        ) : (
          <>
            {/* Google Scholar */}
            <Section title="📚 Google Scholar — Citations per Year">
              {data.google_scholar.citation_graph.length === 0 ? (
                <Empty text="No citation history available. Re-fetch this faculty's metrics from Google Scholar to populate the chart." />
              ) : (
                <>
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart
                      data={data.google_scholar.citation_graph}
                      margin={{ top: 10, right: 10, left: 0, bottom: 0 }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                        stroke="#E5E7EB"
                      />
                      <XAxis
                        dataKey="year"
                        tick={{ fontSize: 11, fill: "#6B7280" }}
                        axisLine={{ stroke: "#E5E7EB" }}
                      />
                      <YAxis
                        tick={{ fontSize: 11, fill: "#6B7280" }}
                        axisLine={{ stroke: "#E5E7EB" }}
                      />
                      <Tooltip
                        contentStyle={{
                          fontSize: 12,
                          borderRadius: 8,
                          border: "1px solid #E5E7EB",
                          boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
                        }}
                        formatter={(v) => [`${v} citations`, "Citations"]}
                        labelFormatter={(y) => `Year: ${y}`}
                      />
                      <Bar dataKey="citations" radius={[4, 4, 0, 0]}>
                        {data.google_scholar.citation_graph.map((_, i) => (
                          <Cell key={i} fill="#2563EB" />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                  <StatRow
                    stats={[
                      { label: "Total Citations", value: data.google_scholar.total_citations },
                      { label: "h-index", value: data.google_scholar.h_index },
                      { label: "i10-index", value: data.google_scholar.i10_index },
                    ]}
                  />
                </>
              )}
            </Section>

            {/* Scopus */}
            <Section title="📄 Scopus — Publications & Citations">
              {data.scopus.papers_by_year.length === 0 ? (
                <Empty text="No Scopus papers found for this faculty." />
              ) : (
                <>
                  {/* Papers per year */}
                  <div
                    style={{
                      fontSize: 12,
                      fontWeight: 600,
                      color: "var(--text-secondary)",
                      marginBottom: 6,
                    }}
                  >
                    Papers per Year
                  </div>
                  <ResponsiveContainer width="100%" height={180}>
                    <BarChart
                      data={data.scopus.papers_by_year}
                      margin={{ top: 5, right: 10, left: 0, bottom: 0 }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                        stroke="#E5E7EB"
                      />
                      <XAxis
                        dataKey="year"
                        tick={{ fontSize: 11, fill: "#6B7280" }}
                        axisLine={{ stroke: "#E5E7EB" }}
                      />
                      <YAxis
                        tick={{ fontSize: 11, fill: "#6B7280" }}
                        axisLine={{ stroke: "#E5E7EB" }}
                      />
                      <Tooltip
                        contentStyle={{
                          fontSize: 12,
                          borderRadius: 8,
                          border: "1px solid #E5E7EB",
                          boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
                        }}
                        formatter={(v) => [`${v} papers`, "Papers"]}
                        labelFormatter={(y) => `Year: ${y}`}
                      />
                      <Bar
                        dataKey="count"
                        fill="#059669"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>

                  {/* Cumulative citations */}
                  {data.scopus.citations_by_year &&
                    data.scopus.citations_by_year.length > 0 && (
                      <>
                        <div
                          style={{
                            fontSize: 12,
                            fontWeight: 600,
                            color: "var(--text-secondary)",
                            marginTop: 20,
                            marginBottom: 6,
                          }}
                        >
                          Cumulative Citations (growth)
                        </div>
                        <ResponsiveContainer width="100%" height={180}>
                          <LineChart
                            data={data.scopus.citations_by_year}
                            margin={{ top: 5, right: 10, left: 0, bottom: 0 }}
                          >
                            <CartesianGrid
                              strokeDasharray="3 3"
                              vertical={false}
                              stroke="#E5E7EB"
                            />
                            <XAxis
                              dataKey="year"
                              tick={{ fontSize: 11, fill: "#6B7280" }}
                              axisLine={{ stroke: "#E5E7EB" }}
                            />
                            <YAxis
                              tick={{ fontSize: 11, fill: "#6B7280" }}
                              axisLine={{ stroke: "#E5E7EB" }}
                            />
                            <Tooltip
                              contentStyle={{
                                fontSize: 12,
                                borderRadius: 8,
                                border: "1px solid #E5E7EB",
                                boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
                              }}
                              formatter={(v, name) => {
                                if (name === "cumulative")
                                  return [`${v} total`, "Cumulative"];
                                return [`${v} new`, "This year"];
                              }}
                              labelFormatter={(y) => `Year: ${y}`}
                            />
                            <Line
                              type="monotone"
                              dataKey="cumulative"
                              stroke="#059669"
                              strokeWidth={2}
                              dot={{ r: 4, fill: "#059669" }}
                              activeDot={{ r: 6 }}
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      </>
                    )}

                  <StatRow
                    stats={[
                      { label: "Total Papers", value: data.scopus.total_papers },
                      { label: "h-index", value: data.scopus.h_index },
                    ]}
                  />
                </>
              )}
            </Section>

            {/* WoS */}
            <Section title="🏛 Web of Science">
              <Empty text={data.wos.reason} />
              <StatRow
                stats={[
                  { label: "Total Papers (from metrics)", value: data.wos.total_papers },
                  { label: "h-index", value: data.wos.h_index },
                ]}
              />
            </Section>
          </>
        )}

        <div
          className="row"
          style={{ marginTop: "var(--space-5)", justifyContent: "flex-end" }}
        >
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
function Section({ title, children }) {
  return (
    <div
      className="card"
      style={{ padding: "var(--space-4)", marginBottom: "var(--space-4)" }}
    >
      <h3 style={{ fontSize: 14, marginBottom: 12 }}>{title}</h3>
      {children}
    </div>
  );
}

function StatRow({ stats }) {
  return (
    <div
      className="row"
      style={{
        marginTop: 14,
        gap: 32,
        fontSize: 12,
        flexWrap: "wrap",
      }}
    >
      {stats.map((s) => (
        <div key={s.label}>
          <div style={{ color: "var(--text-tertiary)", fontSize: 11, marginBottom: 2 }}>
            {s.label}
          </div>
          <div style={{ fontWeight: 600, fontSize: 16 }}>{s.value}</div>
        </div>
      ))}
    </div>
  );
}

function Empty({ text }) {
  return (
    <div
      style={{
        padding: "24px 16px",
        textAlign: "center",
        color: "var(--text-tertiary)",
        fontSize: 12,
        background: "var(--bg-subtle)",
        borderRadius: "var(--radius)",
        lineHeight: 1.6,
      }}
    >
      {text}
    </div>
  );
}

// ============================================================================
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
  maxHeight: "90vh",
  overflowY: "auto",
};

const errorStyle = {
  padding: "12px 14px",
  background: "var(--error-bg)",
  color: "#B91C1C",
  borderRadius: "var(--radius)",
  fontSize: 13,
  border: "1px solid #FECACA",
};