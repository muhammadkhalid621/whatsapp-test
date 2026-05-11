const sampleMessages = [
  "hi, need price for 20 office chairs + 6 desks. opening branch next monday, can someone call today? - Ali",
  "saw your ad. just checking if you do monthly plans maybe later this year, no rush",
  "URGENT: our AC maintenance contract expired and reception is boiling. Need service tomorrow morning if possible.",
  "Can u send catalog for bulk corporate gifting? budget around 12k AED, decision this week",
  "wrong number? I keep getting your promo msgs, remove me pls",
];

const categoryRules = [
  {
    category: "Hot sales lead",
    keywords: ["price", "quote", "budget", "bulk", "decision", "buy", "order"],
    nextAction: "Route to sales and request missing purchase details.",
  },
  {
    category: "Service request",
    keywords: ["maintenance", "service", "expired", "broken", "repair", "support"],
    nextAction: "Create a service ticket and offer the earliest appointment.",
  },
  {
    category: "Nurture lead",
    keywords: ["maybe", "later", "checking", "monthly", "plans", "no rush"],
    nextAction: "Send a short info pack and schedule a light follow-up.",
  },
  {
    category: "Opt-out / not a lead",
    keywords: ["wrong number", "remove", "unsubscribe", "stop", "promo"],
    nextAction: "Suppress contact from campaigns and confirm opt-out.",
  },
];

const urgencyRules = [
  { urgency: "High", keywords: ["urgent", "today", "tomorrow", "asap", "next monday", "boiling"] },
  { urgency: "Medium", keywords: ["decision this week", "this week", "budget", "opening"] },
  { urgency: "Low", keywords: ["no rush", "later", "maybe"] },
];

const messagesInput = document.querySelector("#messages");
const analyzeButton = document.querySelector("#analyze");
const loadSamplesButton = document.querySelector("#loadSamples");
const messageCount = document.querySelector("#messageCount");
const results = document.querySelector("#results");
const summary = document.querySelector("#summary");
const template = document.querySelector("#resultTemplate");

function normalize(text) {
  return text.toLowerCase().replace(/\s+/g, " ").trim();
}

function splitMessages(rawText) {
  return rawText
    .split(/\n+/)
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, 5);
}

function scoreRule(message, rule) {
  return rule.keywords.reduce((score, keyword) => {
    return message.includes(keyword) ? score + 1 : score;
  }, 0);
}

function classify(message) {
  const scored = categoryRules
    .map((rule) => ({ ...rule, score: scoreRule(message, rule) }))
    .sort((a, b) => b.score - a.score);

  return scored[0].score > 0
    ? scored[0]
    : {
        category: "Needs manual review",
        nextAction: "Ask one clarifying question before routing.",
        score: 0,
      };
}

function detectUrgency(message, category) {
  if (category === "Opt-out / not a lead") {
    return { urgency: "Low", reason: "Compliance task, not a revenue or service escalation." };
  }

  for (const rule of urgencyRules) {
    const matched = rule.keywords.find((keyword) => message.includes(keyword));
    if (matched) {
      return { urgency: rule.urgency, reason: `Matched "${matched}" urgency signal.` };
    }
  }

  return { urgency: "Medium", reason: "No explicit deadline; handle in normal business queue." };
}

function extractName(originalMessage) {
  const nameMatch = originalMessage.match(/-\s*([A-Z][a-z]+)/);
  return nameMatch ? nameMatch[1] : "";
}

function aiAssistedReply(originalMessage, category, urgency, nextAction) {
  const name = extractName(originalMessage);
  const greeting = name ? `Hi ${name},` : "Hi,";

  if (category === "Opt-out / not a lead") {
    return `${greeting} thanks for letting us know. We will remove this number from promotional messages. Sorry for the inconvenience.`;
  }

  if (category === "Service request") {
    return `${greeting} sorry about the disruption. We can help with this. Please share your location and preferred time window, and I will check the earliest available service slot.`;
  }

  if (category === "Hot sales lead") {
    return `${greeting} thanks for reaching out. I can help with pricing and availability. Could you confirm the delivery location and any preferred specs so we can send the right quote quickly?`;
  }

  if (category === "Nurture lead") {
    return `${greeting} happy to share the monthly plan options. I will send a short overview now, and we can follow up closer to your timing.`;
  }

  return `${greeting} thanks for the message. Could you share a little more detail so we can route this to the right person?`;
}

function triageMessage(originalMessage) {
  const normalized = normalize(originalMessage);
  const classification = classify(normalized);
  const urgency = detectUrgency(normalized, classification.category);

  return {
    originalMessage,
    category: classification.category,
    urgency: urgency.urgency,
    nextAction: classification.nextAction,
    reason:
      classification.score > 0
        ? `${urgency.reason} Category chosen by deterministic keyword score.`
        : `${urgency.reason} No category rule crossed the threshold.`,
    reply: aiAssistedReply(
      originalMessage,
      classification.category,
      urgency.urgency,
      classification.nextAction,
    ),
  };
}

function render(leads) {
  results.replaceChildren();
  summary.textContent = leads.length
    ? `${leads.length} inbound messages triaged.`
    : "No leads analyzed yet.";

  leads.forEach((lead) => {
    const node = template.content.cloneNode(true);
    node.querySelector(".badge").textContent = lead.category;

    const urgency = node.querySelector(".urgency");
    urgency.textContent = `${lead.urgency} urgency`;
    urgency.classList.add(lead.urgency.toLowerCase());

    node.querySelector(".message").textContent = lead.originalMessage;
    node.querySelector(".action").textContent = lead.nextAction;
    node.querySelector(".reason").textContent = lead.reason;
    node.querySelector(".reply").textContent = lead.reply;
    results.appendChild(node);
  });
}

function updateCount() {
  const count = splitMessages(messagesInput.value).length;
  messageCount.textContent = `${count} ${count === 1 ? "message" : "messages"}`;
}

loadSamplesButton.addEventListener("click", () => {
  messagesInput.value = sampleMessages.join("\n");
  updateCount();
  render(splitMessages(messagesInput.value).map(triageMessage));
});

analyzeButton.addEventListener("click", () => {
  render(splitMessages(messagesInput.value).map(triageMessage));
});

messagesInput.addEventListener("input", updateCount);

messagesInput.value = sampleMessages.join("\n");
updateCount();
render(splitMessages(messagesInput.value).map(triageMessage));
