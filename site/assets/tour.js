// PURPOSE: Hold the Base Liquidator guided tour steps, the plain-words glossary, and the progress logic that remembers where a reader stopped.
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.BaseLiquidatorTour = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var STORAGE_KEY = "base-liquidator-tour-v1";

  var GLOSSARY = {
    wallet: {
      label: "Wallet",
      text: "A wallet is a small program that holds your secret key and lets you approve actions with your money. Your secret key is like the only key to a safe. Anyone who has it can move the money, so you never share it, save it in a file, or paste it into a chat."
    },
    network: {
      label: "Network",
      text: "A network is a shared record of money and loan positions that many computers keep in step. Base is the network this tool watches. No single person can quietly edit that record; a change happens only when the network rules allow it."
    },
    gas: {
      label: "Gas",
      text: "Gas is the small fee the network charges to carry out an action. On Base you pay gas in a coin called ETH. Without a little ETH in the wallet, an action cannot be sent. The plan command shows the estimated cost before anything is sent."
    },
    "loan-health": {
      label: "Loan health",
      text: "Loan health is a measure of how much the loan is backed by the money the borrower put up as a promise, called collateral. When the value of that collateral falls too low compared with the loan, the loan becomes unsafe, and the rules may let someone close it."
    },
    "liquidation-bonus": {
      label: "Liquidation bonus",
      text: "A liquidation bonus is a small extra amount paid out of the borrower's collateral to the person who closes an unsafe loan. It is a reward for doing that work, and it is not guaranteed. Fees and gas can use up the bonus, and a run can fail."
    },
    "flash-loan": {
      label: "Flash loan",
      text: "A flash loan is money borrowed and paid back in the same single action. If the action cannot pay the loan back with the fee, the whole action is undone as if it never happened. Base Liquidator uses a flash loan so it does not need to hold the full loan amount in advance."
    }
  };

  var STEPS = [
    {
      id: "what",
      title: "What Base Liquidator does",
      body: [
        "Base Liquidator is a tool that watches loan positions on the Base network.",
        "A loan is money someone borrowed and promised to pay back with interest. When a loan becomes unsafe, the rules may let anyone close it and earn a small bonus.",
        "Base Liquidator watches for that moment. It can act when the rules pass, and it can pay a small bonus when the rules pass. It does nothing on its own until you choose to deploy and run it."
      ],
      terms: []
    },
    {
      id: "wallet",
      title: "A wallet is your key to the money",
      body: [
        "A wallet holds your secret key and lets you approve actions. Think of the secret key as the only key to a safe.",
        "This project keeps no key and no secret in its files. You type your key only into your own terminal when you decide to deploy.",
        "Never paste a key into a chat, a web page, a file, or a screenshot. No honest helper will ask for it."
      ],
      terms: ["wallet"]
    },
    {
      id: "network",
      title: "The network is the shared record",
      body: [
        "Loan positions live on a network, which many computers keep in step. This tool watches the Base network.",
        "The record changes only when the network rules allow it. That is why the tool checks the rules first and stops when they do not pass.",
        "The live status area on the home page reads public data from the Base network. It is read only: it sends nothing and signs nothing."
      ],
      terms: ["network"]
    },
    {
      id: "gas",
      title: "Gas is the small fee to act",
      body: [
        "Every action on the network costs a small fee called gas. On Base you pay gas in ETH.",
        "The tool has a plan command that shows the estimated gas cost before anything is sent. If the plan says there is not enough ETH for gas, stop and add a little.",
        "Nothing is sent by the plan command. Sending needs your key and an explicit confirmation."
      ],
      terms: ["gas"]
    },
    {
      id: "health",
      title: "Loan health tells you when a loan is in trouble",
      body: [
        "A borrower puts up collateral as a promise to back a loan. Loan health compares that collateral with the size of the loan.",
        "When collateral value falls too low, the loan health drops below the safety line and the loan becomes unsafe.",
        "The tool only acts when a loan is unsafe and every rule passes. It never acts on a healthy loan."
      ],
      terms: ["loan-health"]
    },
    {
      id: "bonus",
      title: "The liquidation bonus is the reward",
      body: [
        "When an unsafe loan is closed, a small liquidation bonus is paid out of the borrower's collateral to the person who closed it.",
        "This bonus is the reason the tool can pay you something back. It is not a promise of profit. Fees and gas can use up the bonus, and a run can fail.",
        "The tool has a minimum profit setting so that a run stops when the bonus would not cover the costs."
      ],
      terms: ["liquidation-bonus"]
    },
    {
      id: "flash-loan",
      title: "A flash loan borrows and repays in one step",
      body: [
        "Closing an unsafe loan can need a large amount of money for a moment. The tool uses a flash loan to borrow that amount.",
        "A flash loan is paid back in the same single action. If the action cannot pay it back with the fee, the whole action is undone. Nothing is left half done.",
        "Because of this, the tool does not need to hold the full loan amount in your wallet."
      ],
      terms: ["flash-loan"]
    },
    {
      id: "keeper",
      title: "The keeper is the watcher",
      body: [
        "A keeper is the program that keeps checking loan positions on a phone or a computer. Base Liquidator includes the keeper code.",
        "The home page has a live status area for three facts: the Base block number, the operator wallet balance, and whether the keeper is running.",
        "If a value cannot be read, the page says Unavailable. It never pretends a failed read is zero."
      ],
      terms: []
    },
    {
      id: "control",
      title: "You are in control of every key step",
      body: [
        "Deploying the contract needs your key and your decision. The tool never deploys by itself.",
        "The download and setup page lists the exact commands, step by step, with the machine each command runs on.",
        "The risk and safety page lists what the tool will never do and the limits you should know before you start."
      ],
      terms: []
    },
    {
      id: "next",
      title: "Where to go next",
      body: [
        "You have reached the end of the tour. Your place is saved on this device, so you can leave and come back.",
        "Next, open the download and setup page for the bundle, the file size, the checksum, and the exact commands.",
        "Before you deploy, read the risk and safety page. If anything is unclear, stop and ask Chenzo first.",
        "Every term in this tour has a plain-words definition. Open any blue term button to read it again."
      ],
      terms: []
    }
  ];

  function clampStep(step, total) {
    var t = Number(total) > 0 ? Number(total) : STEPS.length;
    var n = Number(step);
    if (!Number.isFinite(n)) {
      n = 0;
    }
    n = Math.floor(n);
    if (n < 0) {
      n = 0;
    }
    if (n > t - 1) {
      n = t - 1;
    }
    return n;
  }

  function nextStep(step, total) {
    return clampStep(clampStep(step, total) + 1, total);
  }

  function prevStep(step, total) {
    return clampStep(clampStep(step, total) - 1, total);
  }

  function progressPercent(step, total) {
    var t = Number(total) > 0 ? Number(total) : STEPS.length;
    return Math.round(((clampStep(step, t) + 1) / t) * 100);
  }

  function defaultState() {
    return { step: 0, skipped: false, finished: false };
  }

  function loadProgress(storage, total) {
    var fallback = defaultState();
    if (!storage || typeof storage.getItem !== "function") {
      return fallback;
    }
    var raw = storage.getItem(STORAGE_KEY);
    if (!raw) {
      return fallback;
    }
    var data = null;
    try {
      data = JSON.parse(raw);
    } catch (err) {
      return fallback;
    }
    if (!data || typeof data !== "object") {
      return fallback;
    }
    return {
      step: clampStep(data.step, total),
      skipped: data.skipped === true,
      finished: data.finished === true
    };
  }

  function saveProgress(storage, state, total) {
    if (!storage || typeof storage.setItem !== "function") {
      return false;
    }
    var payload = {
      step: clampStep(state && state.step, total),
      skipped: !!(state && state.skipped === true),
      finished: !!(state && state.finished === true)
    };
    storage.setItem(STORAGE_KEY, JSON.stringify(payload));
    return true;
  }

  function clearProgress(storage) {
    if (!storage || typeof storage.removeItem !== "function") {
      return false;
    }
    storage.removeItem(STORAGE_KEY);
    return true;
  }

  function glossaryFor(term) {
    var entry = GLOSSARY[term];
    if (!entry) {
      return null;
    }
    return { id: term, label: entry.label, text: entry.text };
  }

  function glossaryTerms() {
    return Object.keys(GLOSSARY);
  }

  return {
    STORAGE_KEY: STORAGE_KEY,
    STEPS: STEPS,
    GLOSSARY: GLOSSARY,
    clampStep: clampStep,
    nextStep: nextStep,
    prevStep: prevStep,
    progressPercent: progressPercent,
    loadProgress: loadProgress,
    saveProgress: saveProgress,
    clearProgress: clearProgress,
    glossaryFor: glossaryFor,
    glossaryTerms: glossaryTerms
  };
});
