import { api, both, button, el, message, run, show } from "./common.js";

const REGIONS = {
  koshi: "कोशी / Koshi",
  madhesh: "मधेश / Madhesh",
  bagmati: "बागमती / Bagmati",
  gandaki: "गण्डकी / Gandaki",
  lumbini: "लुम्बिनी / Lumbini",
  karnali: "कर्णाली / Karnali",
  sudurpashchim: "सुदूरपश्चिम / Sudurpashchim",
  outside_nepal: "नेपाल बाहिर / Outside Nepal",
};
const DEVICES = { phone: "फोन / Phone", computer: "कम्प्युटर / Computer" };

// No example queries here: an example would influence how people spell.
const FORMS = {
  dev: [
    "देवनागरीमा लेख्नुहोस्",
    "Write your search in Devanagari.",
  ],
  rom_human: [
    "रोमन अक्षरमा नेपाली लेख्नुहोस्",
    "Write your search in Nepali with Roman letters, spelled the way you text a friend.",
  ],
  codemix: [
    "नेपाली र अङ्ग्रेजी मिसाएर लेख्नुहोस्",
    "Write your search in Nepali mixed with English words, the way you would in a chat. Type the English words in Roman letters.",
  ],
};

const GRADES = [
  ["0: मिल्दैन", "Not relevant"],
  ["1: केही मिल्छ", "Related, but does not fully answer"],
  ["2: उत्तर दिन्छ", "Answers the need"],
];

// The page listens for keys once; each screen sets what they do.
let onKey = null;
document.addEventListener("keydown", (event) => {
  if (!event.ctrlKey && !event.metaKey && !event.altKey && !event.repeat) onKey?.(event);
});

function screen(...children) {
  onKey = null;
  show(...children);
  window.scrollTo(0, 0);
}

function loginScreen() {
  document.getElementById("who").textContent = "";
  const code = el("input", {
    name: "code",
    autocomplete: "off",
    autocapitalize: "none",
    spellcheck: false,
    required: true,
  });
  const form = el(
    "form",
    {
      onsubmit: run(async () => {
        await api("/api/login", { code: code.value });
        await start();
      }),
    },
    el("label", {}, "निमन्त्रणा कोड / Invite code", code),
    el("button", { className: "main" }, "सुरु गर्नुहोस् / Start"),
  );
  screen(both("h1", "स्वागत छ", "Enter the code you were given."), form);
}

const choice = (options) =>
  el(
    "select",
    {},
    el("option", { value: "" }, "भन्न चाहन्नँ / Prefer not to say"),
    ...Object.entries(options).map(([value, text]) => el("option", { value }, text)),
  );

function consentScreen() {
  const agree = el("input", { type: "checkbox", required: true });
  const region = choice(REGIONS);
  const device = choice(DEVICES);
  const point = (nepali, english) => el("li", {}, both("span", nepali, english));
  screen(
    both("h1", "सुरु गर्नुअघि पढ्नुहोस्", "Please read this before you start."),
    el(
      "ul",
      { className: "card" },
      point(
        "यो विद्यार्थीहरूको अनुसन्धान हो। हामी मानिसहरूले नेपाली कसरी टाइप गर्छन् भनेर अध्ययन गर्छौं।",
        "This is a student research project about how people type Nepali when they search.",
      ),
      point(
        "हामी तपाईंले लेखेका खोज, तपाईंले दिएका अङ्क र त्यसको समय राख्छौं। प्रदेश र उपकरण भन्नु ऐच्छिक हो।",
        "We store the searches you write, the grades you give, and when. Region and device are optional.",
      ),
      point(
        "तपाईंको नाम, फोन नम्बर वा इमेल यो साइटमा राखिँदैन। तपाईंलाई w1 जस्तो सङ्केतले मात्र चिनिन्छ। खोजमा आफ्नो वा अरूको निजी जानकारी नलेख्नुहोस्।",
        "This site does not store your name, phone number or email. You appear only as a code such as w1. Do not type private information about yourself or others.",
      ),
      point(
        "तपाईंका खोज र अङ्क CC BY-SA लाइसेन्समा सार्वजनिक गरिनेछन्, जसलाई जोसुकैले प्रयोग गर्न सक्छ।",
        "Your searches and grades will be published under the CC BY-SA licence. Anyone may use them.",
      ),
      point(
        "भाग लिनु स्वैच्छिक हो। तपाईं जुनसुकै बेला छोड्न र आफ्ना सबै डेटा मेटाउन सक्नुहुन्छ। प्रकाशित भइसकेपछि अरूले डाउनलोड गरेका प्रति भने हामी मेटाउन सक्दैनौं।",
        "Taking part is voluntary. You can stop and delete your data at any time. After publication we cannot delete copies that others have downloaded.",
      ),
    ),
    el(
      "form",
      {
        onsubmit: run(async () => {
          await api("/api/consent", {
            agree: agree.checked,
            region: region.value || null,
            device: device.value || null,
          });
          await start();
        }),
      },
      el("label", {}, "प्रदेश (ऐच्छिक) / Region (optional)", region),
      el("label", {}, "उपकरण (ऐच्छिक) / Device (optional)", device),
      el(
        "label",
        {},
        agree,
        "मैले पढें र म सहमत छु। / I have read this and I agree.",
      ),
      el("button", { className: "main" }, "अगाडि बढ्नुहोस् / Continue"),
    ),
    button("बाहिर निस्कनुहोस् / Log out", run(logout), "quiet"),
  );
}

async function logout() {
  await api("/api/logout", {});
  loginScreen();
}

async function homeScreen() {
  const [writing, judging] = await Promise.all([api("/api/writing"), api("/api/judging")]);
  const part = (tasks, finished, title, english, open) => {
    if (!tasks.length) return null;
    const done = tasks.filter(finished).length;
    return el(
      "section",
      { className: "card" },
      both("h2", title, english),
      el("progress", { max: tasks.length, value: done }),
      el("p", {}, `${done} / ${tasks.length}`),
      button(
        done === tasks.length ? "फेरि हेर्नुहोस् / Review" : "सुरु गर्नुहोस् / Continue",
        () => open(tasks),
        "main",
      ),
    );
  };
  screen(
    both("h1", "तपाईंको काम", "Your tasks. You can stop at any time; your work is saved."),
    part(writing, isWritten, "खोज लेख्ने", "Write searches", writingScreen),
    part(judging, isJudged, "अनुच्छेद जाँच्ने", "Judge passages", judgingScreen),
    writing.length + judging.length
      ? null
      : both("p", "अहिले कुनै काम छैन।", "There are no tasks for you right now."),
    el(
      "div",
      { className: "row" },
      button("बाहिर निस्कनुहोस् / Log out", run(logout), "quiet"),
      button("मेरो डेटा मेटाउनुहोस् / Delete my data", withdrawScreen, "quiet danger"),
    ),
  );
}

function withdrawScreen() {
  screen(
    both(
      "h1",
      "आफ्नो सबै डेटा मेटाउने?",
      "Delete everything you wrote and judged? Your code will stop working. This cannot be undone.",
    ),
    el(
      "div",
      { className: "row" },
      button(
        "मेटाउनुहोस् / Delete",
        run(async () => {
          await api("/api/withdraw", {});
          loginScreen();
          message("तपाईंको डेटा मेटाइयो। / Your data was deleted.");
        }),
        "danger",
      ),
      button("फर्कनुहोस् / Go back", run(homeScreen)),
    ),
  );
}

const isWritten = (task) => task.status !== "open";
const isJudged = (task) => task.grade !== null;

// The next unfinished task after `index`, or the first unfinished one, or null.
function nextOpen(tasks, isDone, index) {
  const order = [...tasks.keys()];
  const found = [...order.slice(index + 1), ...order.slice(0, index + 1)].find(
    (i) => !isDone(tasks[i]),
  );
  return found ?? null;
}

const progressBar = (tasks, isDone, index) => {
  const done = tasks.filter(isDone).length;
  return el(
    "div",
    {},
    el("progress", { max: tasks.length, value: done }),
    el("div", { className: "en" }, `${index + 1} / ${tasks.length} (${done} सकियो / done)`),
  );
};

const footer = (tasks, index, open) =>
  el(
    "div",
    { className: "row" },
    index > 0 ? button("← अघिल्लो / Previous", () => open(tasks, index - 1), "quiet") : null,
    index < tasks.length - 1
      ? button("अर्को / Next →", () => open(tasks, index + 1), "quiet")
      : null,
    button("सूचीमा फर्कनुहोस् / Back to tasks", run(homeScreen), "quiet"),
  );

function writingScreen(tasks, index = nextOpen(tasks, isWritten, -1) ?? 0) {
  const task = tasks[index];
  const [nepali, english] = FORMS[task.form];
  // Spelling help is off: we want what people really type.
  const text = el("textarea", {
    rows: 2,
    maxLength: 512,
    value: task.text ?? "",
    spellcheck: false,
    autocomplete: "off",
    autocapitalize: "none",
  });
  text.setAttribute("autocorrect", "off");

  const save = (status) =>
    run(async () => {
      const typed = status === "done" ? text.value : null;
      await api("/api/writing", { need_id: task.need_id, form: task.form, status, text: typed });
      Object.assign(task, { status, text: typed });
      const next = nextOpen(tasks, isWritten, index);
      if (next === null) await homeScreen();
      else writingScreen(tasks, next);
    });
  text.onkeydown = (event) => {
    if (event.key === "Enter" && !event.isComposing) save("done")(event);
  };

  screen(
    progressBar(tasks, isWritten, index),
    el(
      "div",
      { className: "card" },
      both("div", "तपाईं यो कुरा खोज्दै हुनुहुन्छ:", "You want to find:"),
      el("p", { className: "need" }, task.description_np),
    ),
    el("label", {}, both("strong", nepali, english), text),
    button("सुरक्षित गर्नुहोस् / Save", save("done"), "main"),
    el(
      "div",
      { className: "row" },
      button("छोड्नुहोस् / Skip", save("skipped"), "quiet"),
      button("विवरण स्पष्ट छैन / Description is unclear", save("unclear"), "quiet"),
    ),
    footer(tasks, index, writingScreen),
  );
  text.focus();
}

function judgingScreen(tasks, index = nextOpen(tasks, isJudged, -1) ?? 0) {
  const task = tasks[index];
  const choose = (grade) =>
    run(async () => {
      await api("/api/judging", { need_id: task.need_id, pid: task.pid, grade });
      task.grade = grade;
      const next = nextOpen(tasks, isJudged, index);
      if (next === null) await homeScreen();
      else judgingScreen(tasks, next);
    });
  screen(
    progressBar(tasks, isJudged, index),
    el(
      "div",
      { className: "card" },
      both("div", "खोजिएको कुरा:", "Someone wants to find:"),
      el("p", { className: "need" }, task.description_np),
    ),
    el(
      "article",
      { className: "card passage", tabIndex: 0 },
      el("h2", {}, task.title),
      el("p", {}, task.text),
      el("p", { className: "en" }, "नेपाली विकिपिडिया / Nepali Wikipedia, CC BY-SA 4.0"),
    ),
    el(
      "div",
      { className: "row fill grades" },
      ...GRADES.map(([nepali, english], grade) => {
        const choice = button("", choose(grade), task.grade === grade ? "chosen" : "");
        choice.append(both("strong", nepali, english));
        return choice;
      }),
    ),
    el("p", { className: "en" }, "Keys: 0, 1, 2 to grade, ← to go back."),
    footer(tasks, index, judgingScreen),
  );
  onKey = (event) => {
    if (["0", "1", "2"].includes(event.key)) choose(Number(event.key))();
    if (event.key === "ArrowLeft" && index > 0) judgingScreen(tasks, index - 1);
  };
  document.getElementById("main").focus({ preventScroll: true });
}

async function start() {
  let me;
  try {
    me = await api("/api/me");
  } catch (error) {
    loginScreen();
    if (error.status !== 401) message(error.message);
    return;
  }
  document.getElementById("who").textContent = me.person_id;
  if (me.consented) await homeScreen();
  else consentScreen();
}

run(start)();
