(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.FPLSchemaUtils = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  const SUPPORTED_SCHEMA_VERSIONS = new Set([1, 2]);

  function hasOnlyFiniteNumbers(value) {
    if (typeof value === "number") return Number.isFinite(value);
    if (Array.isArray(value)) return value.every(hasOnlyFiniteNumbers);
    if (value && typeof value === "object") {
      return Object.values(value).every(hasOnlyFiniteNumbers);
    }
    return true;
  }

  function isValidSchemaV2Player(player) {
    return (
      player &&
      typeof player === "object" &&
      !Array.isArray(player) &&
      Number.isInteger(player.element_id) &&
      player.element_id > 0 &&
      hasOnlyFiniteNumbers(player)
    );
  }

  function classifyPlayerDataset(payload) {
    if (Array.isArray(payload)) {
      return {
        compatible: true,
        schemaVersion: 1,
        dataset: { players: payload },
      };
    }

    if (
      !payload ||
      typeof payload !== "object" ||
      !Number.isInteger(payload.schema_version) ||
      !SUPPORTED_SCHEMA_VERSIONS.has(payload.schema_version) ||
      !Array.isArray(payload.players)
    ) {
      return { compatible: false, schemaVersion: null };
    }

    if (
      payload.schema_version === 2 &&
      !payload.players.every(isValidSchemaV2Player)
    ) {
      return { compatible: false, schemaVersion: null };
    }

    return {
      compatible: true,
      schemaVersion: payload.schema_version,
      dataset: payload,
    };
  }

  return { classifyPlayerDataset, SUPPORTED_SCHEMA_VERSIONS };
});
