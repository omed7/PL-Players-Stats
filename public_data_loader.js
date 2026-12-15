(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.FPLPublicDataLoader = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  function withTimeout(promise, timeoutMs, message) {
    let timer;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error(message)), timeoutMs);
    });
    return Promise.race([Promise.resolve(promise), timeout]).finally(() => clearTimeout(timer));
  }

  function classifyPayload(payload, classifyDataset) {
    const classified = classifyDataset(payload);
    if (!classified?.compatible) {
      throw new Error("Player dataset is incompatible");
    }
    return classified;
  }

  async function fetchSupabaseSnapshot(config, request, classifyDataset, timeoutMs) {
    if (!config?.supabaseUrl || !config?.supabasePublishableKey) {
      throw new Error("Supabase public reader is not configured");
    }

    const response = await withTimeout(
      request(
        `${config.supabaseUrl.replace(/\/$/, "")}/rest/v1/current_fpl_snapshot?select=payload&limit=1`,
        {
          headers: {
            apikey: config.supabasePublishableKey,
            Authorization: `Bearer ${config.supabasePublishableKey}`,
          },
        },
      ),
      timeoutMs,
      "Supabase request timed out",
    );
    if (!response.ok) throw new Error(`Supabase HTTP ${response.status}`);

    const rows = await withTimeout(response.json(), timeoutMs, "Supabase response timed out");
    if (!Array.isArray(rows) || rows.length !== 1 || !rows[0]?.payload) {
      throw new Error("Supabase has no current published snapshot");
    }

    return {
      ...classifyPayload(rows[0].payload, classifyDataset),
      source: "supabase",
      fallbackReason: null,
    };
  }

  async function fetchStaticSnapshot(request, classifyDataset, timeoutMs) {
    const response = await withTimeout(
      request("players.json", { cache: "no-store" }),
      timeoutMs,
      "Static snapshot request timed out",
    );
    if (!response.ok) throw new Error(`Static snapshot HTTP ${response.status}`);

    return {
      ...classifyPayload(
        await withTimeout(response.json(), timeoutMs, "Static snapshot response timed out"),
        classifyDataset,
      ),
      source: "static",
    };
  }

  async function loadPlayerDataset(options = {}) {
    const request = options.request || fetch;
    const classifyDataset = options.classifyDataset;
    const config = options.config || {};
    const timeoutMs = options.timeoutMs || 8000;

    if (typeof classifyDataset !== "function") {
      throw new Error("Player dataset classifier is required");
    }

    if (config.sourceMode !== "static-only") {
      try {
        return await fetchSupabaseSnapshot(config, request, classifyDataset, timeoutMs);
      } catch (error) {
        if (!config.allowStaticFallback) throw error;
        try {
          const fallback = await fetchStaticSnapshot(request, classifyDataset, timeoutMs);
          return { ...fallback, fallbackReason: error.message };
        } catch (fallbackError) {
          throw new Error(
            `Supabase reader failed (${error.message}); static fallback failed (${fallbackError.message})`,
          );
        }
      }
    }

    return { ...(await fetchStaticSnapshot(request, classifyDataset, timeoutMs)), fallbackReason: null };
  }

  return { loadPlayerDataset };
});
