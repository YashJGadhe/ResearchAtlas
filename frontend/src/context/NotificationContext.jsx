/**
 * NotificationContext — polling + state for the notification system.
 *
 * Behaviour:
 *   - Polls `/notifications/unread-count` every 30s (only when tab is visible)
 *   - When the count changes, fetches the full list + fires a toast
 *   - Pauses polling when the user is not authenticated
 *   - Exposes actions: markRead, markAllRead, deleteOne, clearAll, refresh
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";

import { notificationApi } from "../api/notificationApi.js";
import { useAuth } from "./AuthContext.jsx";
import { useToast } from "../components/Toast.jsx";

const NotificationContext = createContext(null);

const POLL_INTERVAL_MS = 30_000;   // TEMP: 5s for testing 
// Change back to 
// const POLL_INTERVAL_MS = 30_000;   <-- 30s

const INITIAL_FETCH_LIMIT = 30;

export function NotificationProvider({ children }) {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  // Track IDs we've already toasted, so a poll doesn't spam us
  const seenIdsRef = useRef(new Set());
  // Set once the first fetch completes — suppress initial toasts
  const primedRef = useRef(false);

  // ----------------------------------------------------------------
  // Fetch full list
  // ----------------------------------------------------------------
  const fetchList = useCallback(
    async (opts = {}) => {
      if (!user) return;
      setLoading(true);
      try {
        const data = await notificationApi.list({
          limit: INITIAL_FETCH_LIMIT,
          ...opts,
        });
        setNotifications(data.items || []);
        setUnreadCount(data.unread_count || 0);
      } catch {
        // Silent — network blips shouldn't disturb the UI
      } finally {
        setLoading(false);
      }
    },
    [user]
  );

  // ----------------------------------------------------------------
  // Poll just the unread count
  // ----------------------------------------------------------------
  const pollUnread = useCallback(async () => {
    if (!user) return;
    try {
      const count = await notificationApi.unreadCount();
      setUnreadCount((prev) => {
        if (count > prev && primedRef.current) {
          // Something new arrived — refresh the list + toast the newest
          fetchList({ limit: INITIAL_FETCH_LIMIT }).then(() => {
            // The freshest item is at index 0 after refresh
            // We can't rely on closure — use the state from the next tick
          });
        }
        return count;
      });
    } catch {
      // ignore
    }
  }, [user, fetchList]);

  // ----------------------------------------------------------------
  // Initial fetch (once user is available)
  // ----------------------------------------------------------------
  useEffect(() => {
    if (!user) {
      setNotifications([]);
      setUnreadCount(0);
      primedRef.current = false;
      seenIdsRef.current = new Set();
      return;
    }

    (async () => {
      await fetchList();
      primedRef.current = true;
    })();
  }, [user, fetchList]);

  // ----------------------------------------------------------------
  // Polling loop (visibility-aware)
  // ----------------------------------------------------------------
  useEffect(() => {
    if (!user) return;
    let intervalId = null;

    function start() {
      if (intervalId) return;
      intervalId = setInterval(pollUnread, POLL_INTERVAL_MS);
    }
    function stop() {
      if (!intervalId) return;
      clearInterval(intervalId);
      intervalId = null;
    }

    function handleVisibility() {
      if (document.visibilityState === "visible") {
        pollUnread(); // immediate refresh
        start();
      } else {
        stop();
      }
    }

    // Kick off
    if (document.visibilityState === "visible") start();
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      stop();
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [user, pollUnread]);

  // ----------------------------------------------------------------
  // Toast for newly-arrived notifications
  // ----------------------------------------------------------------
  useEffect(() => {
    if (!primedRef.current) return; // skip first load
    const unseen = notifications.filter(
      (n) => !n.read && !seenIdsRef.current.has(n._id)
    );
    // Only toast for items newer than "now - 1 minute" to avoid
    // retroactive toasts when the list grows unexpectedly
    const fresh = unseen.filter((n) => {
      const ts = new Date(n.created_at).getTime();
      return Date.now() - ts < 60_000;
    });

    if (fresh.length > 0) {
      const top = fresh[0];
      showToast(top.title, top.priority === "error" ? "error" : "info", 5000);
    }

    // Record all unseen as seen
    unseen.forEach((n) => seenIdsRef.current.add(n._id));
  }, [notifications, showToast]);

  // ----------------------------------------------------------------
  // Actions
  // ----------------------------------------------------------------
  const markRead = useCallback(async (id) => {
    setNotifications((prev) =>
      prev.map((n) => (n._id === id ? { ...n, read: true } : n))
    );
    setUnreadCount((c) => Math.max(0, c - 1));
    try {
      await notificationApi.markRead(id);
    } catch {
      // Re-fetch on failure to stay consistent
      fetchList();
    }
  }, [fetchList]);

  const markAllRead = useCallback(async () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
    setUnreadCount(0);
    try {
      await notificationApi.markAllRead();
    } catch {
      fetchList();
    }
  }, [fetchList]);

  const deleteOne = useCallback(
    async (id) => {
      setNotifications((prev) => prev.filter((n) => n._id !== id));
      setUnreadCount((c) => {
        const wasUnread = notifications.find((n) => n._id === id && !n.read);
        return wasUnread ? Math.max(0, c - 1) : c;
      });
      try {
        await notificationApi.deleteOne(id);
      } catch {
        fetchList();
      }
    },
    [notifications, fetchList]
  );

  const clearAll = useCallback(async () => {
    setNotifications([]);
    setUnreadCount(0);
    try {
      await notificationApi.clearAll();
    } catch {
      fetchList();
    }
  }, [fetchList]);

  const refresh = useCallback(async () => {
    await fetchList();
  }, [fetchList]);

  const value = {
    unreadCount,
    notifications,
    loading,
    markRead,
    markAllRead,
    deleteOne,
    clearAll,
    refresh,
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  const ctx = useContext(NotificationContext);
  if (!ctx) {
    throw new Error(
      "useNotifications must be used inside <NotificationProvider>"
    );
  }
  return ctx;
}