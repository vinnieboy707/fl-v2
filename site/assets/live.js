// PURPOSE: Read public Base network data for the status area and format it so a failed read shows Unavailable instead of zero.
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.BaseLiquidatorLive = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var RPC_TIMEOUT_MS = 8000;

  function unavailable(reason) {
    return { ok: false, reason: String(reason || "the public read did not answer.") };
  }

  function parseHexQuantity(value) {
    if (typeof value !== "string" || !/^0x[0-9a-fA-F]+$/.test(value)) {
      return null;
    }
    var n = Number.parseInt(value, 16);
    if (!Number.isFinite(n) || n < 0) {
      return null;
    }
    return n;
  }

  function formatBlock(result) {
    if (!result || result.ok !== true) {
      var why = (result && result.reason) || "no answer from a public read node.";
      return {
        status: "unavailable",
        text: "Unavailable. The Base network block could not be read: " + why
      };
    }
    var n = Number(result.value);
    if (!Number.isFinite(n) || n <= 0) {
      return {
        status: "unavailable",
        text: "Unavailable. The Base network returned a value that is not a valid block number."
      };
    }
    return {
      status: "ok",
      value: n,
      text: "Block " + n.toLocaleString("en-US") + " on the Base network."
    };
  }

  function formatWei(weiDecimal) {
    if (typeof weiDecimal !== "string" || !/^[0-9]+$/.test(weiDecimal)) {
      return null;
    }
    var wei;
    try {
      wei = BigInt(weiDecimal);
    } catch (err) {
      return null;
    }
    if (wei < 0n) {
      return null;
    }
    var whole = wei / 1000000000000000000n;
    var frac = wei % 1000000000000000000n;
    var fracText = frac.toString().padStart(18, "0").slice(0, 6);
    return whole.toString() + "." + fracText + " ETH";
  }

  function formatBalance(result) {
    if (!result || result.ok !== true) {
      var why = (result && result.reason) || "no answer from a public read node.";
      return {
        status: "unavailable",
        text: "Unavailable. The operator wallet balance could not be read: " + why
      };
    }
    var text = formatWei(String(result.value));
    if (text === null) {
      return {
        status: "unavailable",
        text: "Unavailable. The Base network returned a balance value that could not be read."
      };
    }
    return {
      status: "ok",
      text: text + " in the operator wallet on the Base network."
    };
  }

  function formatKeeper(result) {
    if (!result || result.ok !== true) {
      var why = (result && result.reason) || "no keeper status source is published yet.";
      return {
        status: "unavailable",
        text: "Unavailable. Whether the keeper is running cannot be confirmed: " + why
      };
    }
    if (result.running === true) {
      return { status: "ok", text: "Running. The keeper reported that it is watching Base." };
    }
    if (result.running === false) {
      return { status: "unavailable", text: "Not running. The keeper reported that it is stopped." };
    }
    return {
      status: "unavailable",
      text: "Unavailable. The keeper status source answered without a clear running value."
    };
  }

  function rpcCall(url, method, params, fetchFn) {
    var doFetch = fetchFn || (typeof fetch === "function" ? fetch : null);
    if (!doFetch) {
      return Promise.reject(new Error("this browser cannot make a network read."));
    }
    var controller = typeof AbortController === "function" ? new AbortController() : null;
    var timer = null;
    if (controller) {
      timer = setTimeout(function () {
        controller.abort();
      }, RPC_TIMEOUT_MS);
    }
    var options = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: method, params: params })
    };
    if (controller) {
      options.signal = controller.signal;
    }
    return doFetch(url, options)
      .then(function (response) {
        if (!response || response.ok !== true) {
          throw new Error("the read node answered with an error status.");
        }
        return response.json();
      })
      .then(function (payload) {
        if (timer !== null) {
          clearTimeout(timer);
        }
        if (!payload || typeof payload !== "object") {
          throw new Error("the read node sent an empty answer.");
        }
        if (payload.error) {
          throw new Error("the read node refused the request.");
        }
        if (payload.result === undefined || payload.result === null) {
          throw new Error("the read node sent no result.");
        }
        return payload.result;
      })
      .catch(function (err) {
        if (timer !== null) {
          clearTimeout(timer);
        }
        throw err;
      });
  }

  function readBlock(rpcUrls, fetchFn) {
    var urls = Array.isArray(rpcUrls) ? rpcUrls.filter(Boolean) : [];
    if (urls.length === 0) {
      return Promise.resolve(unavailable("no public Base read node is configured (TODO)."));
    }
    var lastReason = "no public Base read node answered.";
    var chain = Promise.resolve(null);
    urls.forEach(function (url) {
      chain = chain.then(function (done) {
        if (done) {
          return done;
        }
        return rpcCall(url, "eth_blockNumber", [], fetchFn)
          .then(function (hex) {
            var n = parseHexQuantity(hex);
            if (n === null || n <= 0) {
              lastReason = "the read node sent a block value that is not a number.";
              return null;
            }
            return { ok: true, value: n, source: url };
          })
          .catch(function (err) {
            lastReason = (err && err.message) || "the read node did not answer.";
            return null;
          });
      });
    });
    return chain.then(function (done) {
      return done || unavailable(lastReason);
    });
  }

  function readBalance(rpcUrls, address, fetchFn) {
    if (typeof address !== "string" || !/^0x[0-9a-fA-F]{40}$/.test(address)) {
      return Promise.resolve(unavailable("no operator wallet address is configured (TODO)."));
    }
    var urls = Array.isArray(rpcUrls) ? rpcUrls.filter(Boolean) : [];
    if (urls.length === 0) {
      return Promise.resolve(unavailable("no public Base read node is configured (TODO)."));
    }
    var lastReason = "no public Base read node answered.";
    var chain = Promise.resolve(null);
    urls.forEach(function (url) {
      chain = chain.then(function (done) {
        if (done) {
          return done;
        }
        return rpcCall(url, "eth_getBalance", [address, "latest"], fetchFn)
          .then(function (hex) {
            if (typeof hex !== "string" || !/^0x[0-9a-fA-F]+$/.test(hex)) {
              lastReason = "the read node sent a balance value that is not a number.";
              return null;
            }
            var wei = BigInt(hex).toString();
            return { ok: true, value: wei, source: url };
          })
          .catch(function (err) {
            lastReason = (err && err.message) || "the read node did not answer.";
            return null;
          });
      });
    });
    return chain.then(function (done) {
      return done || unavailable(lastReason);
    });
  }

  function readKeeper(statusUrl, fetchFn) {
    if (typeof statusUrl !== "string" || statusUrl.length === 0) {
      return Promise.resolve(unavailable("no keeper status source is published yet (TODO)."));
    }
    var doFetch = fetchFn || (typeof fetch === "function" ? fetch : null);
    if (!doFetch) {
      return Promise.resolve(unavailable("this browser cannot make a network read."));
    }
    return doFetch(statusUrl, { method: "GET" })
      .then(function (response) {
        if (!response || response.ok !== true) {
          throw new Error("the keeper status source answered with an error status.");
        }
        return response.json();
      })
      .then(function (payload) {
        if (!payload || typeof payload !== "object" || typeof payload.running !== "boolean") {
          return unavailable("the keeper status source answered without a clear running value.");
        }
        return { ok: true, running: payload.running };
      })
      .catch(function (err) {
        return unavailable((err && err.message) || "the keeper status source did not answer.");
      });
  }

  function applyToDocument(doc, results) {
    var map = [
      ["status-block", results.block],
      ["status-balance", results.balance],
      ["status-keeper", results.keeper]
    ];
    map.forEach(function (pair) {
      var card = doc.getElementById(pair[0] + "-card");
      var value = doc.getElementById(pair[0] + "-value");
      if (!value) {
        return;
      }
      value.textContent = pair[1].text;
      if (card && typeof card.setAttribute === "function") {
        card.setAttribute("data-status", pair[1].status);
      }
    });
  }

  return {
    unavailable: unavailable,
    parseHexQuantity: parseHexQuantity,
    formatWei: formatWei,
    formatBlock: formatBlock,
    formatBalance: formatBalance,
    formatKeeper: formatKeeper,
    readBlock: readBlock,
    readBalance: readBalance,
    readKeeper: readKeeper,
    applyToDocument: applyToDocument
  };
});
