(function () {
  "use strict";

  const payload = document.getElementById("pd");
  if (!payload) return;

  const {parts, docs} = JSON.parse(payload.textContent);
  const sheet = document.getElementById("p22-sheet");
  const contents = document.getElementById("p22-contents");
  const cards = document.getElementById("p22-cards");
  const sheetTitle = document.getElementById("p22-sheet-title");
  const sheetCount = sheet.querySelector(".p22-sheet-count");
  const partControl = '[data-k], a[href^="#p-"]';
  const contentsHash = "#contents";
  let returnFocus = null;
  let shown = null;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function kindLine(doc) {
    if (doc.o === false) return "On the record · " + doc.kw;
    if (doc.o === true) return "Not on the record · " + doc.kw;
    return "Kind not given";
  }

  function lang(node, value) {
    const letters = value.match(/[⺀-鿿＀-￯]/g);
    if (letters && letters.length > 0.3 * value.replace(/\s/g, "").length) {
      node.lang = "zh-Hans";
    }
    return node;
  }

  function documentCard(doc, excerpts) {
    const card = element("article", "p22-card");
    const kind = element("p", "p22-card-kind", kindLine(doc));
    kind.dataset.status = doc.o === false ? "record" : doc.o === true ? "other" : "unknown";
    const name = doc.n + (doc.d ? " (" + doc.d + ")" : "");
    card.append(kind, lang(element("p", "p22-card-name", name), name));
    if (doc.a) {
      const link = element("a", "", (doc.s || "Open") + " ↗");
      link.setAttribute("href", doc.a);
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      card.append(link);
    } else {
      card.append(element("p", "p22-card-unavailable", (doc.s ? doc.s + " · " : "") + doc.na));
    }
    if (excerpts.length) {
      const words = element("div", "p22-card-words");
      words.append(element("p", "", "In its words"));
      excerpts.forEach(value => words.append(lang(element("blockquote", "", value), value)));
      card.append(words);
    }
    return card;
  }

  function decoded(value) {
    try {
      return decodeURIComponent(value);
    } catch {
      return value;
    }
  }

  function keyFor(control) {
    const href = control.getAttribute("href") || "";
    return control.getAttribute("data-k") || (href.startsWith("#p-") ? decoded(href.slice(3)) : "");
  }

  function knownPart(key) {
    return Object.hasOwn(parts, key);
  }

  function reveal(target) {
    let changed = false;
    for (let ancestor = target; ancestor; ancestor = ancestor.parentElement) {
      if (ancestor instanceof HTMLDetailsElement && !ancestor.open) {
        ancestor.open = true;
        changed = true;
      }
    }
    return changed;
  }

  function scrollToTarget(target) {
    requestAnimationFrame(() => target.scrollIntoView({block: "nearest"}));
  }

  function route(trigger = null) {
    const fragment = location.hash;
    const key = fragment.startsWith("#p-") ? decoded(fragment.slice(3)) : "";
    const panel = fragment === contentsHash ? contents : knownPart(key) ? sheet : null;
    if (shown === fragment && panel?.open) return;

    if (sheet.open && panel !== sheet) sheet.close();
    if (contents.open && panel !== contents) contents.close();

    if (panel) {
      if (trigger) returnFocus = trigger;
      if (panel === sheet) {
        const part = parts[key];
        const source = trigger || [...document.querySelectorAll(partControl)].find(node => keyFor(node) === key);
        if (source && reveal(source)) scrollToTarget(source);
        if (!returnFocus) returnFocus = source;
        sheetTitle.textContent = part.l;
        const count = part.r.length;
        sheetCount.textContent = count + (count === 1 ? " document" : " documents");
        cards.replaceChildren(...part.r.map(([id, words]) => documentCard(docs[id], words)));
      }
      if (!panel.open) panel.showModal();
      panel.scrollTop = 0;
      if (panel === contents) {
        const current = contents.querySelector("[aria-current]");
        if (current) current.scrollIntoView({block: "center"});
      }
      panel.querySelector("[data-close]").focus({preventScroll: true});
    } else {
      if (returnFocus?.isConnected) returnFocus.focus({preventScroll: true});
      returnFocus = null;
      const target = document.getElementById(decoded(fragment.slice(1)));
      if (target && reveal(target)) scrollToTarget(target);
    }
    shown = fragment;
  }

  function open(fragment, trigger) {
    const state = {...history.state, phone22Panel: true};
    if (sheet.open || contents.open) {
      history.replaceState(history.state, "", fragment);
    } else {
      history.pushState(state, "", fragment);
    }
    route(trigger);
  }

  function close() {
    if (history.state?.phone22Panel) {
      history.back();
    } else {
      history.replaceState(history.state, "", location.pathname + location.search);
      route();
    }
  }

  document.querySelectorAll(partControl).forEach(control => {
    if (!knownPart(keyFor(control))) return;
    control.setAttribute("aria-haspopup", "dialog");
    if (!control.matches("a[href],button")) {
      control.tabIndex = 0;
      control.setAttribute("role", "button");
    }
  });

  document.addEventListener("click", event => {
    const target = event.target.closest("[data-close], [data-contents], " + partControl + ', a[href^="#"]');
    if (!target) return;
    if (target.hasAttribute("data-close")) {
      close();
      return;
    }
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (target.hasAttribute("data-contents")) {
      event.preventDefault();
      open(contentsHash, target);
      return;
    }
    const key = keyFor(target);
    if (knownPart(key)) {
      event.preventDefault();
      open("#p-" + encodeURIComponent(key), target);
      return;
    }
    const anchor = target.getAttribute("href");
    const destination = anchor && document.getElementById(decoded(anchor.slice(1)));
    if (destination) reveal(destination);
  });

  document.addEventListener("keydown", event => {
    if (event.key !== " " && event.key !== "Enter") return;
    const control = event.target.closest(partControl);
    if (!control || !knownPart(keyFor(control))) return;
    if (event.key === "Enter" && control.matches("a[href],button")) return;
    event.preventDefault();
    open("#p-" + encodeURIComponent(keyFor(control)), control);
  });

  for (const panel of [sheet, contents]) {
    panel.addEventListener("cancel", event => {
      event.preventDefault();
      close();
    });
    panel.addEventListener("click", event => {
      if (event.target !== panel) return;
      const box = panel.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX >= box.right ||
          event.clientY < box.top || event.clientY >= box.bottom) close();
    });
    panel.addEventListener("keydown", event => {
      if (event.key !== "Tab") return;
      const focusable = [...panel.querySelectorAll("a[href],button:not([disabled])")];
      const first = focusable.at(0);
      const last = focusable.at(-1);
      if (!event.shiftKey && event.target === last || event.shiftKey && event.target === first) {
        event.preventDefault();
        (event.shiftKey ? last : first)?.focus();
      }
    });
  }
  window.addEventListener("popstate", () => route());
  window.addEventListener("hashchange", () => route());

  // Give an address opened directly at a panel the same Back behavior as a tap.
  const initial = location.hash;
  if (!history.state?.phone22Panel &&
      (initial === contentsHash || initial.startsWith("#p-") && knownPart(decoded(initial.slice(3))))) {
    history.replaceState(history.state, "", location.pathname + location.search);
    history.pushState({...history.state, phone22Panel: true}, "", initial);
  }
  route();
}());
