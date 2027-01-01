// PURPOSE: Hold the public read-only settings for the Base Liquidator status area, with TODO marks where a value is not known.
(function (root) {
  "use strict";

  var BaseLiquidatorConfig = {
    // Base mainnet chain id, taken from the bundle file config/base-v2.json inside the zip.
    CHAIN_ID: 8453,
    // Public read-only RPC endpoints. No key is needed, and nothing is signed or sent.
    RPC_URLS: ["https://mainnet.base.org", "https://base.llamarpc.com"],
    // Operator wallet address, taken from the bundle file config/base-v2.json inside the zip.
    OPERATOR_ADDRESS: "0xB2B33E9464c060aF8e6B95eaF77FE3954e7E13A0",
    // TODO: no keeper status source is published yet. Leave empty so the page says Unavailable.
    KEEPER_STATUS_URL: "",
    // Public explorer link used by the page.
    EXPLORER_ADDRESS_URL: "https://basescan.org/address/"
  };

  if (typeof module === "object" && module.exports) {
    module.exports = BaseLiquidatorConfig;
  } else {
    root.BaseLiquidatorConfig = BaseLiquidatorConfig;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
