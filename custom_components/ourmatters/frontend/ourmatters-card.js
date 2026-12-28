const T = globalThis, B = T.ShadowRoot && (T.ShadyCSS === void 0 || T.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, F = /* @__PURE__ */ Symbol(), Q = /* @__PURE__ */ new WeakMap();
let dt = class {
  constructor(t, e, i) {
    if (this._$cssResult$ = !0, i !== F) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t, this.t = e;
  }
  get styleSheet() {
    let t = this.o;
    const e = this.t;
    if (B && t === void 0) {
      const i = e !== void 0 && e.length === 1;
      i && (t = Q.get(e)), t === void 0 && ((this.o = t = new CSSStyleSheet()).replaceSync(this.cssText), i && Q.set(e, t));
    }
    return t;
  }
  toString() {
    return this.cssText;
  }
};
const bt = (o) => new dt(typeof o == "string" ? o : o + "", void 0, F), vt = (o, ...t) => {
  const e = o.length === 1 ? o[0] : t.reduce((i, s, r) => i + ((n) => {
    if (n._$cssResult$ === !0) return n.cssText;
    if (typeof n == "number") return n;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + n + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + o[r + 1], o[0]);
  return new dt(e, o, F);
}, wt = (o, t) => {
  if (B) o.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
  else for (const e of t) {
    const i = document.createElement("style"), s = T.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = e.cssText, o.appendChild(i);
  }
}, G = B ? (o) => o : (o) => o instanceof CSSStyleSheet ? ((t) => {
  let e = "";
  for (const i of t.cssRules) e += i.cssText;
  return bt(e);
})(o) : o;
const { is: kt, defineProperty: xt, getOwnPropertyDescriptor: At, getOwnPropertyNames: Ct, getOwnPropertySymbols: St, getPrototypeOf: Et } = Object, M = globalThis, Y = M.trustedTypes, Pt = Y ? Y.emptyScript : "", It = M.reactiveElementPolyfillSupport, E = (o, t) => o, R = { toAttribute(o, t) {
  switch (t) {
    case Boolean:
      o = o ? Pt : null;
      break;
    case Object:
    case Array:
      o = o == null ? o : JSON.stringify(o);
  }
  return o;
}, fromAttribute(o, t) {
  let e = o;
  switch (t) {
    case Boolean:
      e = o !== null;
      break;
    case Number:
      e = o === null ? null : Number(o);
      break;
    case Object:
    case Array:
      try {
        e = JSON.parse(o);
      } catch {
        e = null;
      }
  }
  return e;
} }, ht = (o, t) => !kt(o, t), J = { attribute: !0, type: String, converter: R, reflect: !1, useDefault: !1, hasChanged: ht };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), M.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
let k = class extends HTMLElement {
  static addInitializer(t) {
    this._$Ei(), (this.l ??= []).push(t);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(t, e = J) {
    if (e.state && (e.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(t) && ((e = Object.create(e)).wrapped = !0), this.elementProperties.set(t, e), !e.noAccessor) {
      const i = /* @__PURE__ */ Symbol(), s = this.getPropertyDescriptor(t, i, e);
      s !== void 0 && xt(this.prototype, t, s);
    }
  }
  static getPropertyDescriptor(t, e, i) {
    const { get: s, set: r } = At(this.prototype, t) ?? { get() {
      return this[e];
    }, set(n) {
      this[e] = n;
    } };
    return { get: s, set(n) {
      const a = s?.call(this);
      r?.call(this, n), this.requestUpdate(t, a, i);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(t) {
    return this.elementProperties.get(t) ?? J;
  }
  static _$Ei() {
    if (this.hasOwnProperty(E("elementProperties"))) return;
    const t = Et(this);
    t.finalize(), t.l !== void 0 && (this.l = [...t.l]), this.elementProperties = new Map(t.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(E("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(E("properties"))) {
      const e = this.properties, i = [...Ct(e), ...St(e)];
      for (const s of i) this.createProperty(s, e[s]);
    }
    const t = this[Symbol.metadata];
    if (t !== null) {
      const e = litPropertyMetadata.get(t);
      if (e !== void 0) for (const [i, s] of e) this.elementProperties.set(i, s);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [e, i] of this.elementProperties) {
      const s = this._$Eu(e, i);
      s !== void 0 && this._$Eh.set(s, e);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(t) {
    const e = [];
    if (Array.isArray(t)) {
      const i = new Set(t.flat(1 / 0).reverse());
      for (const s of i) e.unshift(G(s));
    } else t !== void 0 && e.push(G(t));
    return e;
  }
  static _$Eu(t, e) {
    const i = e.attribute;
    return i === !1 ? void 0 : typeof i == "string" ? i : typeof t == "string" ? t.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((t) => this.enableUpdating = t), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((t) => t(this));
  }
  addController(t) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(t), this.renderRoot !== void 0 && this.isConnected && t.hostConnected?.();
  }
  removeController(t) {
    this._$EO?.delete(t);
  }
  _$E_() {
    const t = /* @__PURE__ */ new Map(), e = this.constructor.elementProperties;
    for (const i of e.keys()) this.hasOwnProperty(i) && (t.set(i, this[i]), delete this[i]);
    t.size > 0 && (this._$Ep = t);
  }
  createRenderRoot() {
    const t = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return wt(t, this.constructor.elementStyles), t;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((t) => t.hostConnected?.());
  }
  enableUpdating(t) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((t) => t.hostDisconnected?.());
  }
  attributeChangedCallback(t, e, i) {
    this._$AK(t, i);
  }
  _$ET(t, e) {
    const i = this.constructor.elementProperties.get(t), s = this.constructor._$Eu(t, i);
    if (s !== void 0 && i.reflect === !0) {
      const r = (i.converter?.toAttribute !== void 0 ? i.converter : R).toAttribute(e, i.type);
      this._$Em = t, r == null ? this.removeAttribute(s) : this.setAttribute(s, r), this._$Em = null;
    }
  }
  _$AK(t, e) {
    const i = this.constructor, s = i._$Eh.get(t);
    if (s !== void 0 && this._$Em !== s) {
      const r = i.getPropertyOptions(s), n = typeof r.converter == "function" ? { fromAttribute: r.converter } : r.converter?.fromAttribute !== void 0 ? r.converter : R;
      this._$Em = s;
      const a = n.fromAttribute(e, r.type);
      this[s] = a ?? this._$Ej?.get(s) ?? a, this._$Em = null;
    }
  }
  requestUpdate(t, e, i, s = !1, r) {
    if (t !== void 0) {
      const n = this.constructor;
      if (s === !1 && (r = this[t]), i ??= n.getPropertyOptions(t), !((i.hasChanged ?? ht)(r, e) || i.useDefault && i.reflect && r === this._$Ej?.get(t) && !this.hasAttribute(n._$Eu(t, i)))) return;
      this.C(t, e, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(t, e, { useDefault: i, reflect: s, wrapped: r }, n) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(t) && (this._$Ej.set(t, n ?? e ?? this[t]), r !== !0 || n !== void 0) || (this._$AL.has(t) || (this.hasUpdated || i || (e = void 0), this._$AL.set(t, e)), s === !0 && this._$Em !== t && (this._$Eq ??= /* @__PURE__ */ new Set()).add(t));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (e) {
      Promise.reject(e);
    }
    const t = this.scheduleUpdate();
    return t != null && await t, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
        for (const [s, r] of this._$Ep) this[s] = r;
        this._$Ep = void 0;
      }
      const i = this.constructor.elementProperties;
      if (i.size > 0) for (const [s, r] of i) {
        const { wrapped: n } = r, a = this[s];
        n !== !0 || this._$AL.has(s) || a === void 0 || this.C(s, void 0, r, a);
      }
    }
    let t = !1;
    const e = this._$AL;
    try {
      t = this.shouldUpdate(e), t ? (this.willUpdate(e), this._$EO?.forEach((i) => i.hostUpdate?.()), this.update(e)) : this._$EM();
    } catch (i) {
      throw t = !1, this._$EM(), i;
    }
    t && this._$AE(e);
  }
  willUpdate(t) {
  }
  _$AE(t) {
    this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(t)), this.updated(t);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(t) {
    return !0;
  }
  update(t) {
    this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
  }
  updated(t) {
  }
  firstUpdated(t) {
  }
};
k.elementStyles = [], k.shadowRootOptions = { mode: "open" }, k[E("elementProperties")] = /* @__PURE__ */ new Map(), k[E("finalized")] = /* @__PURE__ */ new Map(), It?.({ ReactiveElement: k }), (M.reactiveElementVersions ??= []).push("2.1.2");
const Z = globalThis, X = (o) => o, N = Z.trustedTypes, tt = N ? N.createPolicy("lit-html", { createHTML: (o) => o }) : void 0, ut = "$lit$", f = `lit$${Math.random().toFixed(9).slice(2)}$`, pt = "?" + f, zt = `<${pt}>`, w = document, P = () => w.createComment(""), I = (o) => o === null || typeof o != "object" && typeof o != "function", V = Array.isArray, Dt = (o) => V(o) || typeof o?.[Symbol.iterator] == "function", j = `[ 	
\f\r]`, S = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, et = /-->/g, it = />/g, $ = RegExp(`>|${j}(?:([^\\s"'>=/]+)(${j}*=${j}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), st = /'/g, ot = /"/g, _t = /^(?:script|style|textarea|title)$/i, Lt = (o) => (t, ...e) => ({ _$litType$: o, strings: t, values: e }), l = Lt(1), A = /* @__PURE__ */ Symbol.for("lit-noChange"), d = /* @__PURE__ */ Symbol.for("lit-nothing"), rt = /* @__PURE__ */ new WeakMap(), v = w.createTreeWalker(w, 129);
function gt(o, t) {
  if (!V(o) || !o.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return tt !== void 0 ? tt.createHTML(t) : t;
}
const Tt = (o, t) => {
  const e = o.length - 1, i = [];
  let s, r = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", n = S;
  for (let a = 0; a < e; a++) {
    const c = o[a];
    let u, h, p = -1, g = 0;
    for (; g < c.length && (n.lastIndex = g, h = n.exec(c), h !== null); ) g = n.lastIndex, n === S ? h[1] === "!--" ? n = et : h[1] !== void 0 ? n = it : h[2] !== void 0 ? (_t.test(h[2]) && (s = RegExp("</" + h[2], "g")), n = $) : h[3] !== void 0 && (n = $) : n === $ ? h[0] === ">" ? (n = s ?? S, p = -1) : h[1] === void 0 ? p = -2 : (p = n.lastIndex - h[2].length, u = h[1], n = h[3] === void 0 ? $ : h[3] === '"' ? ot : st) : n === ot || n === st ? n = $ : n === et || n === it ? n = S : (n = $, s = void 0);
    const y = n === $ && o[a + 1].startsWith("/>") ? " " : "";
    r += n === S ? c + zt : p >= 0 ? (i.push(u), c.slice(0, p) + ut + c.slice(p) + f + y) : c + f + (p === -2 ? a : y);
  }
  return [gt(o, r + (o[e] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), i];
};
class z {
  constructor({ strings: t, _$litType$: e }, i) {
    let s;
    this.parts = [];
    let r = 0, n = 0;
    const a = t.length - 1, c = this.parts, [u, h] = Tt(t, e);
    if (this.el = z.createElement(u, i), v.currentNode = this.el.content, e === 2 || e === 3) {
      const p = this.el.content.firstChild;
      p.replaceWith(...p.childNodes);
    }
    for (; (s = v.nextNode()) !== null && c.length < a; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (const p of s.getAttributeNames()) if (p.endsWith(ut)) {
          const g = h[n++], y = s.getAttribute(p).split(f), L = /([.?@])?(.*)/.exec(g);
          c.push({ type: 1, index: r, name: L[2], strings: y, ctor: L[1] === "." ? Nt : L[1] === "?" ? Mt : L[1] === "@" ? qt : q }), s.removeAttribute(p);
        } else p.startsWith(f) && (c.push({ type: 6, index: r }), s.removeAttribute(p));
        if (_t.test(s.tagName)) {
          const p = s.textContent.split(f), g = p.length - 1;
          if (g > 0) {
            s.textContent = N ? N.emptyScript : "";
            for (let y = 0; y < g; y++) s.append(p[y], P()), v.nextNode(), c.push({ type: 2, index: ++r });
            s.append(p[g], P());
          }
        }
      } else if (s.nodeType === 8) if (s.data === pt) c.push({ type: 2, index: r });
      else {
        let p = -1;
        for (; (p = s.data.indexOf(f, p + 1)) !== -1; ) c.push({ type: 7, index: r }), p += f.length - 1;
      }
      r++;
    }
  }
  static createElement(t, e) {
    const i = w.createElement("template");
    return i.innerHTML = t, i;
  }
}
function C(o, t, e = o, i) {
  if (t === A) return t;
  let s = i !== void 0 ? e._$Co?.[i] : e._$Cl;
  const r = I(t) ? void 0 : t._$litDirective$;
  return s?.constructor !== r && (s?._$AO?.(!1), r === void 0 ? s = void 0 : (s = new r(o), s._$AT(o, e, i)), i !== void 0 ? (e._$Co ??= [])[i] = s : e._$Cl = s), s !== void 0 && (t = C(o, s._$AS(o, t.values), s, i)), t;
}
class Ot {
  constructor(t, e) {
    this._$AV = [], this._$AN = void 0, this._$AD = t, this._$AM = e;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(t) {
    const { el: { content: e }, parts: i } = this._$AD, s = (t?.creationScope ?? w).importNode(e, !0);
    v.currentNode = s;
    let r = v.nextNode(), n = 0, a = 0, c = i[0];
    for (; c !== void 0; ) {
      if (n === c.index) {
        let u;
        c.type === 2 ? u = new D(r, r.nextSibling, this, t) : c.type === 1 ? u = new c.ctor(r, c.name, c.strings, this, t) : c.type === 6 && (u = new jt(r, this, t)), this._$AV.push(u), c = i[++a];
      }
      n !== c?.index && (r = v.nextNode(), n++);
    }
    return v.currentNode = w, s;
  }
  p(t) {
    let e = 0;
    for (const i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(t, i, e), e += i.strings.length - 2) : i._$AI(t[e])), e++;
  }
}
class D {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(t, e, i, s) {
    this.type = 2, this._$AH = d, this._$AN = void 0, this._$AA = t, this._$AB = e, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
  }
  get parentNode() {
    let t = this._$AA.parentNode;
    const e = this._$AM;
    return e !== void 0 && t?.nodeType === 11 && (t = e.parentNode), t;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(t, e = this) {
    t = C(this, t, e), I(t) ? t === d || t == null || t === "" ? (this._$AH !== d && this._$AR(), this._$AH = d) : t !== this._$AH && t !== A && this._(t) : t._$litType$ !== void 0 ? this.$(t) : t.nodeType !== void 0 ? this.T(t) : Dt(t) ? this.k(t) : this._(t);
  }
  O(t) {
    return this._$AA.parentNode.insertBefore(t, this._$AB);
  }
  T(t) {
    this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
  }
  _(t) {
    this._$AH !== d && I(this._$AH) ? this._$AA.nextSibling.data = t : this.T(w.createTextNode(t)), this._$AH = t;
  }
  $(t) {
    const { values: e, _$litType$: i } = t, s = typeof i == "number" ? this._$AC(t) : (i.el === void 0 && (i.el = z.createElement(gt(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(e);
    else {
      const r = new Ot(s, this), n = r.u(this.options);
      r.p(e), this.T(n), this._$AH = r;
    }
  }
  _$AC(t) {
    let e = rt.get(t.strings);
    return e === void 0 && rt.set(t.strings, e = new z(t)), e;
  }
  k(t) {
    V(this._$AH) || (this._$AH = [], this._$AR());
    const e = this._$AH;
    let i, s = 0;
    for (const r of t) s === e.length ? e.push(i = new D(this.O(P()), this.O(P()), this, this.options)) : i = e[s], i._$AI(r), s++;
    s < e.length && (this._$AR(i && i._$AB.nextSibling, s), e.length = s);
  }
  _$AR(t = this._$AA.nextSibling, e) {
    for (this._$AP?.(!1, !0, e); t !== this._$AB; ) {
      const i = X(t).nextSibling;
      X(t).remove(), t = i;
    }
  }
  setConnected(t) {
    this._$AM === void 0 && (this._$Cv = t, this._$AP?.(t));
  }
}
class q {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(t, e, i, s, r) {
    this.type = 1, this._$AH = d, this._$AN = void 0, this.element = t, this.name = e, this._$AM = s, this.options = r, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = d;
  }
  _$AI(t, e = this, i, s) {
    const r = this.strings;
    let n = !1;
    if (r === void 0) t = C(this, t, e, 0), n = !I(t) || t !== this._$AH && t !== A, n && (this._$AH = t);
    else {
      const a = t;
      let c, u;
      for (t = r[0], c = 0; c < r.length - 1; c++) u = C(this, a[i + c], e, c), u === A && (u = this._$AH[c]), n ||= !I(u) || u !== this._$AH[c], u === d ? t = d : t !== d && (t += (u ?? "") + r[c + 1]), this._$AH[c] = u;
    }
    n && !s && this.j(t);
  }
  j(t) {
    t === d ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
  }
}
class Nt extends q {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t) {
    this.element[this.name] = t === d ? void 0 : t;
  }
}
class Mt extends q {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t) {
    this.element.toggleAttribute(this.name, !!t && t !== d);
  }
}
class qt extends q {
  constructor(t, e, i, s, r) {
    super(t, e, i, s, r), this.type = 5;
  }
  _$AI(t, e = this) {
    if ((t = C(this, t, e, 0) ?? d) === A) return;
    const i = this._$AH, s = t === d && i !== d || t.capture !== i.capture || t.once !== i.once || t.passive !== i.passive, r = t !== d && (i === d || s);
    s && this.element.removeEventListener(this.name, this, i), r && this.element.addEventListener(this.name, this, t), this._$AH = t;
  }
  handleEvent(t) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, t) : this._$AH.handleEvent(t);
  }
}
class jt {
  constructor(t, e, i) {
    this.element = t, this.type = 6, this._$AN = void 0, this._$AM = e, this.options = i;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(t) {
    C(this, t);
  }
}
const Ut = Z.litHtmlPolyfillSupport;
Ut?.(z, D), (Z.litHtmlVersions ??= []).push("3.3.3");
const Ht = (o, t, e) => {
  const i = e?.renderBefore ?? t;
  let s = i._$litPart$;
  if (s === void 0) {
    const r = e?.renderBefore ?? null;
    i._$litPart$ = s = new D(t.insertBefore(P(), r), r, void 0, e ?? {});
  }
  return s._$AI(o), s;
};
const K = globalThis;
class x extends k {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const t = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= t.firstChild, t;
  }
  update(t) {
    const e = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = Ht(e, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return A;
  }
}
x._$litElement$ = !0, x.finalized = !0, K.litElementHydrateSupport?.({ LitElement: x });
const Wt = K.litElementPolyfillSupport;
Wt?.({ LitElement: x });
(K.litElementVersions ??= []).push("4.2.2");
const mt = {
  editor: {
    labels: { entry_id: "Przestrzeń", list: "Lista", types: "Typy list", title: "Tytuł", show_done: "Pokazuj zrobione" },
    helpers: {
      entry_id: "Puste: pierwsza przestrzeń",
      list: "Puste: kafelki wszystkich list",
      title: "Puste: nazwa listy albo przestrzeni"
    },
    shopping: "Zakupy",
    todo: "Zadania",
    missing: (o) => `${o} (nie znaleziono)`
  },
  lists: "Listy",
  newList: "Nowa lista",
  listName: "Nazwa listy",
  shopping: "Zakupy",
  todo: "Zadania",
  create: "Utwórz",
  cancel: "Anuluj",
  allDone: "Wszystko zrobione",
  toBuy: (o) => `${o} do kupienia`,
  openTasks: (o) => `${o} otwartych`,
  addProduct: "Dodaj produkt…",
  addTask: "Dodaj zadanie…",
  qty: "Ilość",
  unit: "j.m.",
  category: "Kategoria",
  noCategory: "Bez kategorii",
  none: "brak",
  add: "Dodaj",
  bought: "Kupione",
  done: "Zrobione",
  overdue: "Po terminie",
  others: "Pozostałe",
  emptyShopping: "Lista zakupów jest pusta.",
  emptyTodo: "Brak zadań.",
  back: "Wróć do list",
  edit: "Edycja",
  name: "Nazwa",
  notes: "Notatka",
  store: "Sklep",
  due: "Termin",
  priority: "Priorytet",
  priorities: ["Brak", "Niski", "Średni", "Wysoki"],
  person: "Osoba",
  list: "Lista",
  save: "Zapisz",
  delete: "Usuń",
  readOnly: "Tylko podgląd",
  notConfigured: "Integracja OurMatters nie jest skonfigurowana.",
  listNotFound: (o) => `Nie znaleziono listy „${o}”.`,
  today: "dziś",
  tomorrow: "jutro",
  yesterday: "wczoraj",
  conflict: "Ktoś właśnie zmienił tę pozycję. Sprawdź dane i zapisz ponownie.",
  loading: "Ładowanie…",
  icon: "Ikona",
  listIcon: "Ikona listy",
  chooseIcon: "Wybierz ikonę",
  changeIcon: "Zmień ikonę listy",
  defaultIcon: "Domyślna",
  groupByCategory: "Grupuj według kategorii",
  showCategories: "Pokaż kategorie",
  hideCategories: "Ukryj kategorie",
  iconInvalid: "Ikona musi mieć postać mdi:nazwa, np. mdi:pill.",
  pantry: "Magazyn",
  backToList: "Wróć do listy",
  searchOrAdd: "Szukaj albo dodaj produkt…",
  search: "Szukaj…",
  all: (o) => `Wszystkie (${o})`,
  missing: (o) => `Brakuje (${o})`,
  emptyPantry: "Magazyn jest pusty. Dodaj rzeczy, które stale kupujesz: po odhaczeniu na liście ich stan sam urośnie.",
  noProduct: "Nie ma takiego produktu.",
  nothingMissing: "Niczego nie brakuje.",
  onList: (o) => `na liście: ${o}`,
  alreadyOnList: (o, t) => `„${o}” już jest na liście (${t}).`,
  used: (o) => `Zużyto: ${o}`,
  put: (o) => `Dołóż: ${o}`,
  buy: (o) => `Dodaj do listy: ${o}`,
  product: "Stały produkt",
  linked: "Stały produkt: po odhaczeniu trafi do Magazynu",
  saveAsProduct: "Zapisz jako stały produkt w Magazynie",
  stock: "Stan (sztuki)",
  productExists: "Ten produkt już jest w Magazynie.",
  deleteProduct: (o) => `Usunąć „${o}” z Magazynu razem ze stanem? Pozycje na liście zostaną.`
}, Rt = {
  ...mt,
  editor: {
    labels: { entry_id: "Space", list: "List", types: "List types", title: "Title", show_done: "Show completed" },
    helpers: {
      entry_id: "Empty: the first space",
      list: "Empty: tiles with all lists",
      title: "Empty: name of the list or space"
    },
    shopping: "Shopping",
    todo: "Tasks",
    missing: (o) => `${o} (not found)`
  },
  lists: "Lists",
  newList: "New list",
  listName: "List name",
  shopping: "Shopping",
  todo: "Tasks",
  create: "Create",
  cancel: "Cancel",
  allDone: "All done",
  toBuy: (o) => `${o} to buy`,
  openTasks: (o) => `${o} open`,
  addProduct: "Add product…",
  addTask: "Add task…",
  qty: "Qty",
  unit: "unit",
  category: "Category",
  noCategory: "No category",
  none: "none",
  add: "Add",
  bought: "Bought",
  done: "Done",
  overdue: "Overdue",
  others: "Other",
  emptyShopping: "The shopping list is empty.",
  emptyTodo: "No tasks.",
  back: "Back to lists",
  edit: "Edit",
  name: "Name",
  notes: "Notes",
  store: "Store",
  due: "Due",
  priority: "Priority",
  priorities: ["None", "Low", "Medium", "High"],
  person: "Assignee",
  list: "List",
  save: "Save",
  delete: "Delete",
  readOnly: "View only",
  notConfigured: "The OurMatters integration is not configured.",
  listNotFound: (o) => `List “${o}” not found.`,
  today: "today",
  tomorrow: "tomorrow",
  yesterday: "yesterday",
  conflict: "Someone just changed this item. Check the data and save again.",
  loading: "Loading…",
  icon: "Icon",
  listIcon: "List icon",
  chooseIcon: "Choose icon",
  changeIcon: "Change list icon",
  defaultIcon: "Default",
  groupByCategory: "Group by category",
  showCategories: "Show categories",
  hideCategories: "Hide categories",
  iconInvalid: "The icon must look like mdi:name, e.g. mdi:pill.",
  pantry: "Pantry",
  backToList: "Back to the list",
  searchOrAdd: "Search or add a product…",
  search: "Search…",
  all: (o) => `All (${o})`,
  missing: (o) => `Out of stock (${o})`,
  emptyPantry: "The pantry is empty. Add things you buy regularly: their stock grows when you check them off the list.",
  noProduct: "No such product.",
  nothingMissing: "Nothing is out of stock.",
  onList: (o) => `on the list: ${o}`,
  alreadyOnList: (o, t) => `“${o}” is already on the list (${t}).`,
  used: (o) => `Used one: ${o}`,
  put: (o) => `Add one: ${o}`,
  buy: (o) => `Add to the list: ${o}`,
  product: "Standing product",
  linked: "Standing product: goes to the pantry when checked off",
  saveAsProduct: "Save as a standing product in the pantry",
  stock: "Stock (pieces)",
  productExists: "This product is already in the pantry.",
  deleteProduct: (o) => `Remove “${o}” from the pantry with its stock? Items on the list will stay.`
};
function yt(o) {
  return o?.startsWith("pl") ? mt : Rt;
}
function ft(o, t) {
  const e = t.trim().toLowerCase();
  return o.find((i) => i.id === t || i.entity_id === t) ?? o.find((i) => i.name.toLowerCase() === e);
}
let nt;
function $t() {
  return nt ??= (async () => {
    try {
      await (await (await window.loadCardHelpers?.())?.createCardElement({ type: "button", entity: "sun.sun" }))?.constructor?.getConfigElement?.();
    } catch {
    }
  })(), nt;
}
class Bt extends x {
  static {
    this.properties = {
      hass: { attribute: !1 },
      _config: { state: !0 },
      _entries: { state: !0 },
      _lists: { state: !0 }
    };
  }
  setConfig(t) {
    this._config = t;
  }
  updated() {
    if (!this.hass || !this._config) return;
    this._listsOf || $t();
    const t = this._config.entry_id ?? "";
    this._listsOf !== `entry:${t}` && (this._listsOf = `entry:${t}`, this._load(t));
  }
  async _load(t) {
    this._lists = void 0;
    const [e, i] = await Promise.all([
      this.hass.callWS({ type: "ourmatters/entries" }).catch(() => []),
      this.hass.callWS({ type: "ourmatters/lists", ...t ? { entry_id: t } : {} }).then((s) => s.lists).catch(() => [])
    ]);
    this._listsOf === `entry:${t}` && (this._entries = e, this._lists = i);
  }
  get _t() {
    return yt(this.hass?.language).editor;
  }
  render() {
    const t = this._config;
    if (!this.hass || !t || !this._entries) return d;
    const e = t.list ? ft(this._lists ?? [], t.list) : void 0;
    return l`<ha-form
      .hass=${this.hass}
      .data=${{ ...t, list: e?.id ?? t.list }}
      .schema=${this._schema(t, this._entries, e)}
      .computeLabel=${(i) => this._t.labels[i.name] ?? i.name}
      .computeHelper=${(i) => this._t.helpers[i.name]}
      @value-changed=${this._changed}
    ></ha-form>`;
  }
  _schema(t, e, i) {
    const s = (u, h = {}) => ({ select: { mode: "dropdown", options: u, ...h } }), r = e.map((u) => ({ value: u.entry_id, label: u.title })), n = !!t.entry_id && !e.some((u) => u.entry_id === t.entry_id);
    n && r.push({ value: t.entry_id, label: this._t.missing(t.entry_id) });
    const a = this._lists ?? [], c = a.map((u) => {
      const h = a.some((p) => p.id !== u.id && p.name === u.name);
      return { value: u.id, label: h && u.entity_id ? `${u.name} (${u.entity_id})` : u.name };
    });
    return t.list && !i && c.push({ value: t.list, label: this._lists ? this._t.missing(t.list) : t.list }), [
      ...e.length > 1 || n ? [{ name: "entry_id", selector: s(r) }] : [],
      { name: "list", selector: s(c) },
      ...t.list ? [] : [
        {
          name: "types",
          selector: s([{ value: "shopping", label: this._t.shopping }, { value: "todo", label: this._t.todo }], { mode: "list", multiple: !0 })
        }
      ],
      { name: "title", selector: { text: {} } },
      { name: "show_done", selector: { boolean: {} } }
    ];
  }
  _changed(t) {
    t.stopPropagation();
    const e = this._config, i = { ...t.detail.value };
    (i.entry_id || void 0) !== e.entry_id ? delete i.list : i.list && !i.entry_id && (this._entries?.length ?? 0) > 1 && (i.entry_id = this._entries[0].entry_id);
    for (const s of ["entry_id", "list", "title"]) i[s] || delete i[s];
    i.types?.length || delete i.types, this._config = i, this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: i }, bubbles: !0, composed: !0 }));
  }
}
customElements.get("ourmatters-card-editor") || customElements.define("ourmatters-card-editor", Bt);
const Ft = "0.5.1", b = (o) => o.toLowerCase().trim().replace(/\s+/g, " ");
function U(o) {
  if (!o) return !1;
  const t = new Date(o);
  return (t.getHours() === 0 && t.getMinutes() === 0 ? new Date(t.getFullYear(), t.getMonth(), t.getDate() + 1) : t).getTime() < Date.now();
}
function Zt(o) {
  if (!o) return "";
  const t = new Date(o), e = (i) => String(i).padStart(2, "0");
  return `${t.getFullYear()}-${e(t.getMonth() + 1)}-${e(t.getDate())}T${e(t.getHours())}:${e(t.getMinutes())}`;
}
const at = (o) => o ? new Date(o).toISOString() : null, O = { shopping: "mdi:cart-outline", todo: "mdi:clipboard-check-outline" }, lt = /^mdi:[a-z0-9]+(-[a-z0-9]+)*$/, H = (o) => o.icon || O[o.type], _ = (o) => o.type === "shopping" && o.show_categories !== !1, m = (o) => l`<span class="cat-icon" aria-hidden="true">${o ? o.icon || "🏷️" : l`<ha-icon icon="mdi:tag-outline"></ha-icon>`}</span>`;
let ct;
function Vt() {
  return customElements.get("ha-icon-picker") ? Promise.resolve(!0) : (ct ??= (async () => (await $t(), Promise.race([
    customElements.whenDefined("ha-icon-picker").then(() => !0),
    new Promise((o) => setTimeout(() => o(!!customElements.get("ha-icon-picker")), 3e3))
  ])))(), ct);
}
function W(o, t) {
  if (o == null) return t ?? "";
  const e = Number.isInteger(o) ? String(o) : o.toLocaleString(void 0, { maximumFractionDigits: 3 });
  return t ? `${e} ${t}` : `×${e}`;
}
class Kt extends x {
  constructor() {
    super(), this._subscribing = !1, this._lists = [], this._canWrite = !1, this._space = "", this._showDone = !1, this._addingList = !1, this._loaded = !1, this._newListIcon = "", this._quickCategory = "", this._pantry = !1, this._products = [], this._query = "", this._onlyMissing = !1, this._tallies = {}, this._hasIconPicker = !!customElements.get("ha-icon-picker");
  }
  static {
    this.properties = {
      hass: { attribute: !1 },
      _config: { state: !0 },
      _lists: { state: !0 },
      _canWrite: { state: !0 },
      _space: { state: !0 },
      _entryId: { state: !0 },
      _listId: { state: !0 },
      _detail: { state: !0 },
      _editing: { state: !0 },
      _draft: { state: !0 },
      _showDone: { state: !0 },
      _error: { state: !0 },
      _addingList: { state: !0 },
      _loaded: { state: !0 },
      _iconDialog: { state: !0 },
      _newListIcon: { state: !0 },
      _newListType: { state: !0 },
      _hasIconPicker: { state: !0 },
      _quickCategory: { state: !0 },
      _pickingCategory: { state: !0 },
      _pantry: { state: !0 },
      _products: { state: !0 },
      _query: { state: !0 },
      _onlyMissing: { state: !0 },
      _product: { state: !0 },
      _tallies: { state: !0 },
      _notice: { state: !0 }
    };
  }
  // --- API karty Lovelace ---
  static getStubConfig() {
    return {};
  }
  static getConfigElement() {
    return document.createElement("ourmatters-card-editor");
  }
  setConfig(t) {
    if (t.types && !Array.isArray(t.types)) throw new Error("types: oczekiwano listy, np. [shopping]");
    this._config && this._config.entry_id !== t.entry_id && (this._unsubscribe(), this._entryId = void 0, this._lists = []), this._config = { ...t }, this._showDone = !!t.show_done, this._closeList(), this.hass && this._load();
  }
  getCardSize() {
    return this._listId ? 6 : 3;
  }
  getGridOptions() {
    return { columns: 12, min_columns: 4, rows: "auto" };
  }
  get t() {
    return yt(this.hass?.language);
  }
  // --- Dane ---
  updated(t) {
    t.has("hass") && this.hass && !this._loaded && (this._loaded = !0, this._load());
  }
  connectedCallback() {
    super.connectedCallback(), this.hass && this._loaded && this._subscribe();
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._unsubscribe();
  }
  async _load() {
    const t = this._config;
    try {
      const e = await this.hass.callWS({ type: "ourmatters/lists", ...t.entry_id ? { entry_id: t.entry_id } : {} });
      if (t !== this._config) return;
      if (this._entryId = e.entry_id, this._space = e.space_name, this._canWrite = e.can_write, this._lists = e.lists, this._error = void 0, t.list && !this._listId) {
        const i = ft(e.lists, t.list);
        i ? this._listId = i.id : this._error = this.t.listNotFound(t.list);
      }
      this._listId && await this._loadItems(), this._subscribe();
    } catch (e) {
      if (t !== this._config) return;
      this._error = e.message ?? this.t.notConfigured;
    }
  }
  async _loadItems() {
    const t = this._listId;
    if (t)
      try {
        const e = await this.hass.callWS({ type: "ourmatters/items", entry_id: this._entryId, list_id: t }), { products: i } = e.list.type === "shopping" ? await this.hass.callWS({ type: "ourmatters/products", entry_id: this._entryId, list_id: t }) : { products: [] };
        if (this._listId !== t) return;
        this._detail = e, this._products = i.map((s) => {
          const r = this._products.find((n) => n.id === s.id);
          return r && r.version > s.version ? r : s;
        });
      } catch {
        this._listId === t && this._closeList();
      }
  }
  _closeList() {
    this._listId = void 0, this._detail = void 0, this._products = [], this._closePantry();
  }
  _closePantry() {
    this._pantry = !1, this._product = void 0, this._query = "", this._onlyMissing = !1;
  }
  async _subscribe() {
    const t = this._entryId;
    if (!(this._unsub || this._subscribing || !t)) {
      this._subscribing = !0;
      try {
        this._unsub = await this.hass.connection.subscribeMessage((e) => this._onEvent(e), {
          type: "ourmatters/subscribe",
          entry_id: t
        });
      } finally {
        this._subscribing = !1;
      }
      this._entryId !== t && (this._unsubscribe(), this._subscribe());
    }
  }
  _unsubscribe() {
    this._unsub?.(), this._unsub = void 0;
  }
  _onEvent(t) {
    clearTimeout(this._refreshTimer), this._refreshTimer = window.setTimeout(() => {
      this._refresh();
    }, 150);
  }
  async _refresh() {
    const t = await this.hass.callWS({ type: "ourmatters/lists", entry_id: this._entryId });
    this._lists = t.lists, this._canWrite = t.can_write, this._listId && (t.lists.some((e) => e.id === this._listId) ? await this._loadItems() : this._closeList());
  }
  async _ws(t) {
    try {
      const e = await this.hass.callWS({ entry_id: this._entryId, ...t });
      return this._error = void 0, e;
    } catch (e) {
      const i = e, s = t.type === "ourmatters/product/create" || t.type === "ourmatters/product/update";
      this._error = i.code === "conflict" ? s ? this.t.productExists : this.t.conflict : i.message ?? String(e);
      return;
    }
  }
  // --- Akcje ---
  _open(t) {
    this._closeList(), this._listId = t.id, this._showDone = !!this._config.show_done, this._loadItems();
  }
  async _toggle(t) {
    if (!this._canWrite || !this._detail) return;
    const e = t.status === "done" ? "open" : "done";
    this._detail = { ...this._detail, items: this._detail.items.map((s) => s.id === t.id ? { ...s, status: e } : s) }, await this._ws({ type: "ourmatters/item/update", item_id: t.id, item: { status: e } }) || await this._loadItems();
  }
  async _quickAdd(t) {
    t.preventDefault();
    const e = t.target, i = new FormData(e), s = String(i.get("title") ?? "").trim();
    if (!s || !this._detail) return;
    const r = { title: s };
    if (this._detail.list.type === "shopping") {
      const n = String(i.get("quantity") ?? "").replace(",", ".");
      n && (r.quantity = Number(n)), i.get("unit") && (r.unit = String(i.get("unit")));
      const a = this._quickCategoryOf(this._detail);
      a && (r.category_id = a.id);
    } else i.get("due") && (r.due_at = at(String(i.get("due"))));
    if (await this._ws({ type: "ourmatters/item/create", list_id: this._detail.list.id, item: r })) {
      e.elements.namedItem("title").value = "";
      const n = e.elements.namedItem("quantity");
      n && (n.value = "");
      const a = e.elements.namedItem("unit");
      a && (a.value = ""), await this._loadItems();
    }
  }
  _quickCategoryOf(t) {
    return _(t.list) ? t.categories.find((e) => e.id === this._quickCategory) : void 0;
  }
  _pickCategory(t) {
    this._pickingCategory === "edit" ? this._set("category_id", t) : this._pickingCategory === "product" ? this._setProduct("category_id", t) : this._quickCategory = t, this._pickingCategory = void 0;
  }
  async _clearDone() {
    const t = this._detail?.items.filter((e) => e.status === "done") ?? [];
    for (const e of t) await this._ws({ type: "ourmatters/item/delete", item_id: e.id });
    await this._loadItems();
  }
  _edit(t) {
    this._editing = t, this._draft = {
      title: t.title,
      notes: t.notes ?? "",
      quantity: t.quantity?.toString() ?? "",
      unit: t.unit ?? "",
      category_id: t.category_id ?? "",
      store_id: t.store_id ?? "",
      due: Zt(t.due_at),
      priority: t.priority ?? 0,
      assignee_id: t.assignee_id ?? "",
      list_id: t.list_id,
      save_product: !1
    };
  }
  async _saveEdit(t) {
    if (t.preventDefault(), !this._editing || !this._draft || !this._detail) return;
    const e = this._draft, i = { title: e.title.trim(), notes: e.notes.trim() || null };
    this._detail.list.type === "shopping" ? (i.quantity = e.quantity ? Number(e.quantity.replace(",", ".")) : null, i.unit = e.unit.trim() || null, _(this._detail.list) && (i.category_id = e.category_id || null), i.store_id = e.store_id || null, e.save_product && !this._editing.product_id && (i.save_product = !0)) : (i.due_at = at(e.due), i.priority = Number(e.priority) || null, i.assignee_id = e.assignee_id || null), e.list_id !== this._editing.list_id && (i.list_id = e.list_id), await this._ws({ type: "ourmatters/item/update", item_id: this._editing.id, item: i }) && (this._editing = void 0, await this._loadItems());
  }
  async _deleteEdit() {
    this._editing && await this._ws({ type: "ourmatters/item/delete", item_id: this._editing.id }) && (this._editing = void 0, await this._loadItems());
  }
  async _createList(t) {
    t.preventDefault();
    const e = new FormData(t.target), i = String(e.get("name") ?? "").trim();
    if (!i) return;
    const s = { type: "ourmatters/list/create", name: i, list_type: String(e.get("list_type")) };
    this._newListIcon && (s.icon = this._newListIcon), s.list_type === "shopping" && !e.has("categories") && (s.show_categories = !1), await this._ws(s) && (this._closeNewList(), await this._refresh());
  }
  _closeNewList() {
    this._addingList = !1, this._newListIcon = "", this._newListType = void 0;
  }
  async _toggleCategories(t) {
    await this._ws({ type: "ourmatters/list/update", list_id: t.id, show_categories: !_(t) }) && await this._refresh();
  }
  _openIconDialog(t) {
    this._iconDialog = t, this._hasIconPicker || Vt().then((e) => this._hasIconPicker = e);
  }
  async _saveIcon(t) {
    t.preventDefault();
    const e = this._iconDialog;
    if (!e) return;
    const i = e.value.trim();
    if (i && !lt.test(i)) {
      this._error = this.t.iconInvalid;
      return;
    }
    if (!e.listId) {
      this._newListIcon = i, this._iconDialog = void 0;
      return;
    }
    await this._ws({ type: "ourmatters/list/update", list_id: e.listId, icon: i || null }) && (this._iconDialog = void 0, await this._refresh());
  }
  _set(t, e) {
    this._draft && (this._draft = { ...this._draft, [t]: e });
  }
  // --- Magazyn ---
  _notify(t) {
    clearTimeout(this._noticeTimer), this._notice = t, t && (this._noticeTimer = window.setTimeout(() => this._notice = void 0, 6e3));
  }
  _keepProduct(t) {
    const e = this._products.find((i) => i.id === t.id);
    !e || e.version > t.version || (this._products = this._products.map((i) => i.id === t.id ? t : i));
  }
  /** Stan razem ze zmianami, na które jeszcze nie ma odpowiedzi. */
  _stockOf(t) {
    const e = this._tallies[t.id];
    return Math.max(0, t.stock + (e ? e.waiting + (e.version === t.version ? e.sent : 0) : 0));
  }
  async _tally(t, e, i, s) {
    const r = this._tallies[t], n = (u) => this._tallies = { ...this._tallies, [t]: u };
    if (r) {
      n({ ...r, waiting: r.waiting + e });
      return;
    }
    for (n({ waiting: e, sent: 0, version: 0 }); this._tallies[t].waiting; ) {
      const u = this._tallies[t].waiting;
      if (n({ waiting: 0, sent: u, version: i() }), !await s(u)) break;
    }
    const { [t]: a, ...c } = this._tallies;
    this._tallies = c;
  }
  _adjust(t, e) {
    this._tally(
      t.id,
      e,
      () => this._products.find((i) => i.id === t.id)?.version ?? t.version,
      async (i) => {
        const s = await this._ws({ type: "ourmatters/product/stock", product_id: t.id, delta: i });
        return s && this._keepProduct(s), !!s;
      }
    );
  }
  _buy(t) {
    this._tally(
      `buy:${t.id}`,
      1,
      () => t.version,
      async (e) => {
        const i = await this._ws({ type: "ourmatters/product/buy", product_id: t.id, count: e });
        if (!i) return !1;
        if (this._notify(i.changed ? void 0 : this.t.alreadyOnList(i.item.title, W(i.item.quantity, i.item.unit))), i.changed && this._detail?.list.id === i.item.list_id) {
          const s = this._detail.items.filter((r) => r.id !== i.item.id);
          this._detail = { ...this._detail, items: [...s, i.item] };
        }
        return i.changed;
      }
    );
  }
  async _addProduct(t) {
    t.preventDefault();
    const e = this._detail, i = this._query.trim();
    if (!e || !i || this._products.some((n) => b(n.name) === b(i))) return;
    const s = _(e.list) ? e.items.find((n) => n.status === "open" && b(n.title) === b(i))?.category_id : null, r = this._quickCategoryOf(e)?.id ?? s ?? null;
    await this._ws({ type: "ourmatters/product/create", list_id: e.list.id, name: i, category_id: r }) && (this._query = "", await this._loadItems());
  }
  _openProduct(t) {
    const e = this._stockOf(t);
    this._product = { initial: { ...t, stock: e }, name: t.name, category_id: t.category_id ?? "", stock: String(e) };
  }
  _setProduct(t, e) {
    this._product && (this._product = { ...this._product, [t]: e });
  }
  async _saveProduct(t) {
    t.preventDefault();
    const e = this._product;
    if (!e) return;
    const i = {};
    e.name.trim() !== e.initial.name && (i.name = e.name.trim()), e.category_id !== (e.initial.category_id ?? "") && (i.category_id = e.category_id || null);
    const s = e.initial.id;
    if (Object.keys(i).length) {
      const r = await this._ws({ type: "ourmatters/product/update", product_id: s, ...i });
      if (!r) return;
      this._keepProduct(r);
    }
    if (Number(e.stock) !== e.initial.stock) {
      const r = await this._ws({ type: "ourmatters/product/stock", product_id: s, set: Number(e.stock) });
      if (!r) return;
      this._keepProduct(r);
    }
    this._product = void 0;
  }
  async _deleteProduct() {
    const t = this._product?.initial;
    !t || !confirm(this.t.deleteProduct(t.name)) || await this._ws({ type: "ourmatters/product/delete", product_id: t.id }) && (this._product = void 0, this._products = this._products.filter((e) => e.id !== t.id));
  }
  // --- Widoki ---
  render() {
    const t = this._pantry && !!this._detail, e = t ? `${this.t.pantry} · ${this._detail.list.name}` : this._config?.title ?? (this._listId && this._detail ? this._detail.list.name : this._space || "OurMatters"), i = this._listId ? this._lists.find((s) => s.id === this._listId) : void 0;
    return l`
      <ha-card>
        <div class="head">
          ${t ? l`<button class="icon-btn" @click=${this._closePantry} title=${this.t.backToList} aria-label=${this.t.backToList}>‹</button>` : this._listId && !this._config.list ? l`<button class="icon-btn" @click=${this._closeList} title=${this.t.back} aria-label=${this.t.back}>‹</button>` : d}
          ${i && !t ? this._canWrite ? l`<button
                  class="icon-btn list-icon"
                  title=${this.t.changeIcon}
                  @click=${() => this._openIconDialog({ listId: i.id, type: i.type, value: i.icon ?? "" })}
                >
                  <ha-icon icon=${H(i)}></ha-icon>
                </button>` : l`<ha-icon class="list-icon" icon=${H(i)}></ha-icon>` : d}
          <div class="title">${e}</div>
          ${i && i.type === "shopping" && !t ? l`<button class="icon-btn list-icon" title=${this.t.pantry} aria-label=${this.t.pantry} @click=${() => this._pantry = !0}>
                <ha-icon icon="mdi:package-variant-closed"></ha-icon>
              </button>` : d}
          ${i && i.type === "shopping" && this._canWrite && !t ? l`<button
                class="icon-btn list-icon"
                title=${_(i) ? this.t.hideCategories : this.t.showCategories}
                aria-label=${_(i) ? this.t.hideCategories : this.t.showCategories}
                @click=${() => this._toggleCategories(i)}
              >
                <ha-icon icon=${_(i) ? "mdi:format-list-group" : "mdi:format-list-bulleted"}></ha-icon>
              </button>` : d}
          ${!this._canWrite && this._loaded && this._entryId ? l`<span class="badge">${this.t.readOnly}</span>` : d}
        </div>
        ${this._error ? l`<div class="error" @click=${() => this._error = void 0}>${this._error}</div>` : d}
        ${this._notice ? l`<div class="notice" role="status" @click=${() => this._notify(void 0)}>${this._notice}</div>` : d}
        ${t ? this._renderPantry(this._detail) : this._listId ? this._renderList() : this._renderOverview()}
        ${this._editing ? this._renderEditor() : d}
        ${this._product && this._detail ? this._renderProductEditor(this._product, this._detail) : d}
        ${this._pickingCategory && this._detail ? this._renderCategoryDialog(this._detail) : d}
        ${this._iconDialog ? this._renderIconDialog(this._iconDialog) : d}
      </ha-card>
    `;
  }
  _renderOverview() {
    const t = this._config?.types?.length ? this._config.types : ["shopping", "todo"], e = this._lists.filter((i) => t.includes(i.type));
    return !this._entryId && !this._error ? l`<div class="muted pad">${this.t.loading}</div>` : l`
      <div class="tiles">
        ${e.map(
      (i) => l`
            <button class="tile" @click=${() => this._open(i)}>
              <ha-icon icon=${H(i)}></ha-icon>
              <span class="tile-name">${i.name}</span>
              <span class="tile-meta">${i.open_count === 0 ? this.t.allDone : i.type === "shopping" ? this.t.toBuy(i.open_count) : this.t.openTasks(i.open_count)}</span>
            </button>
          `
    )}
        ${this._canWrite ? this._addingList ? l`
                <form class="tile new-list" @submit=${this._createList}>
                  <div class="row name-row">
                    <button
                      type="button"
                      class="icon-btn list-icon"
                      title=${this.t.chooseIcon}
                      @click=${() => this._openIconDialog({ type: this._newListType ?? t[0], value: this._newListIcon })}
                    >
                      <ha-icon icon=${this._newListIcon || "mdi:shape-outline"}></ha-icon>
                    </button>
                    <input class="grow" name="name" placeholder=${this.t.listName} required />
                  </div>
                  <select
                    name="list_type"
                    @change=${(i) => this._newListType = i.target.value}
                  >
                    ${t.map((i) => l`<option value=${i}>${i === "shopping" ? this.t.shopping : this.t.todo}</option>`)}
                  </select>
                  ${(this._newListType ?? t[0]) === "shopping" ? l`<label class="check-row"><input type="checkbox" name="categories" checked />${this.t.groupByCategory}</label>` : d}
                  <div class="row">
                    <button class="btn primary" type="submit">${this.t.create}</button>
                    <button class="btn" type="button" @click=${this._closeNewList}>${this.t.cancel}</button>
                  </div>
                </form>
              ` : l`<button class="tile add" @click=${() => this._addingList = !0}>+ ${this.t.newList}</button>` : d}
      </div>
    `;
  }
  _renderList() {
    const t = this._detail;
    if (!t) return l`<div class="muted pad">${this.t.loading}</div>`;
    const e = t.items.filter((r) => r.status === "open"), i = t.items.filter((r) => r.status === "done").sort((r, n) => (n.completed_at ?? "").localeCompare(r.completed_at ?? ""));
    let s;
    if (t.list.type === "shopping" && !_(t.list))
      s = e.length ? [{ key: "open", title: "", items: e }] : [];
    else if (t.list.type === "shopping") {
      const r = [...t.categories].sort((n, a) => n.sort_order - a.sort_order);
      s = r.map((n) => ({ key: n.id, title: n.name, icon: m(n), items: e.filter((a) => a.category_id === n.id) })).concat([{ key: "none", title: this.t.noCategory, icon: m(void 0), items: e.filter((n) => !n.category_id || !r.some((a) => a.id === n.category_id)) }]).filter((n) => n.items.length);
    } else {
      const r = [...e].sort((c, u) => c.due_at && u.due_at ? c.due_at.localeCompare(u.due_at) || (u.priority ?? 0) - (c.priority ?? 0) : c.due_at ? -1 : u.due_at ? 1 : (u.priority ?? 0) - (c.priority ?? 0) || c.position - u.position), n = r.filter((c) => U(c.due_at)), a = r.filter((c) => !U(c.due_at));
      s = [
        { key: "overdue", title: this.t.overdue, items: n, cls: "overdue" },
        { key: "rest", title: n.length ? this.t.others : "", items: a }
      ].filter((c) => c.items.length);
    }
    return l`
      ${this._canWrite ? this._renderQuickAdd(t) : d}
      ${s.length === 0 && i.length === 0 ? l`<div class="muted pad center">${t.list.type === "shopping" ? this.t.emptyShopping : this.t.emptyTodo}</div>` : d}
      ${s.map(
      (r) => l`
          ${r.title ? l`<div class="group ${r.cls ?? ""}">${r.icon ?? d}${r.title}</div>` : d}
          <ul>
            ${r.items.map((n) => this._renderItem(n, t))}
          </ul>
        `
    )}
      ${i.length ? l`
            <div class="done-head">
              <button class="link" @click=${() => this._showDone = !this._showDone}>
                ${this._showDone ? "▾" : "▸"} ${t.list.type === "shopping" ? this.t.bought : this.t.done} (${i.length})
              </button>
              ${this._canWrite ? l`<button class="link" @click=${this._clearDone}>${this.t.delete}</button>` : d}
            </div>
            ${this._showDone ? l`<ul>${i.map((r) => this._renderItem(r, t))}</ul>` : d}
          ` : d}
    `;
  }
  _renderPantry(t) {
    const e = b(this._query), i = this._products.filter((h) => b(h.name).includes(e) && !(this._onlyMissing && h.stock)).sort((h, p) => h.name.localeCompare(p.name, this.hass.language)), s = _(t.list) ? [...t.categories].sort((h, p) => h.sort_order - p.sort_order) : [], r = [
      ...s.map((h) => ({ title: h.name, icon: m(h), products: i.filter((p) => p.category_id === h.id) })),
      {
        title: _(t.list) ? this.t.noCategory : "",
        icon: m(void 0),
        products: i.filter((h) => !s.some((p) => p.id === h.category_id))
      }
    ].filter((h) => h.products.length), n = this._quickCategoryOf(t), a = `${this.t.category}: ${n?.name ?? this.t.none}`, c = this._products.some((h) => b(h.name) === e), u = this._canWrite ? this.t.searchOrAdd : this.t.search;
    return l`
      <form class="quick" @submit=${this._addProduct}>
        ${this._canWrite && _(t.list) ? l`<button type="button" class="cat-btn" title=${a} aria-label=${a} @click=${() => this._pickingCategory = "quick"}>
              ${m(n)}
            </button>` : d}
        <input
          class="grow"
          maxlength="300"
          placeholder=${u}
          aria-label=${u}
          autocomplete="off"
          .value=${this._query}
          @input=${(h) => this._query = h.target.value}
        />
        ${this._canWrite ? l`<button class="btn primary" type="submit" ?disabled=${!e || c} title=${c ? this.t.productExists : ""}>${this.t.add}</button>` : d}
      </form>
      ${this._products.length ? l`<div class="filter" role="group">
            ${[!1, !0].map(
      (h) => l`<button class="btn ${this._onlyMissing === h ? "on" : ""}" aria-pressed=${this._onlyMissing === h} @click=${() => this._onlyMissing = h}>
                ${h ? this.t.missing(this._products.filter((p) => !p.stock).length) : this.t.all(this._products.length)}
              </button>`
    )}
          </div>` : l`<div class="muted pad center">${this.t.emptyPantry}</div>`}
      ${this._products.length && !r.length ? l`<div class="muted pad center">${e ? this.t.noProduct : this.t.nothingMissing}</div>` : d}
      ${r.map(
      (h) => l`
          ${h.title ? l`<div class="group">${h.icon}${h.title}</div>` : d}
          <ul>
            ${h.products.map((p) => this._renderProduct(p, t))}
          </ul>
        `
    )}
    `;
  }
  _renderProduct(t, e) {
    const i = this._stockOf(t), s = e.items.find((r) => r.product_id === t.id && r.status === "open");
    return l`
      <li class="product ${i ? "" : "missing"}">
        <button class="main" @click=${() => this._openProduct(t)}>
          <span class="item-title">${t.name}</span>
          ${s ? l`<span class="on-list">${this.t.onList(W(s.quantity, s.unit) || "×1")}</span>` : d}
        </button>
        ${this._canWrite ? l`<button class="step" ?disabled=${i === 0} title=${this.t.used(t.name)} aria-label=${this.t.used(t.name)} @click=${() => this._adjust(t, -1)}>−</button>` : d}
        <output title=${this.t.stock}>${i}</output>
        ${this._canWrite ? l`
              <button class="step" title=${this.t.put(t.name)} aria-label=${this.t.put(t.name)} @click=${() => this._adjust(t, 1)}>+</button>
              <button class="step cart" title=${this.t.buy(t.name)} aria-label=${this.t.buy(t.name)} @click=${() => this._buy(t)}>
                <ha-icon icon="mdi:cart-plus"></ha-icon>
              </button>
            ` : d}
      </li>
    `;
  }
  _renderProductEditor(t, e) {
    const i = e.categories.find((r) => r.id === t.category_id), s = () => this._product = void 0;
    return l`
      <div class="backdrop" @click=${(r) => r.target === r.currentTarget && s()}>
        <form class="dialog" @submit=${this._saveProduct}>
          <div class="dialog-head">
            <span>${this.t.product}</span>
            <button type="button" class="icon-btn" aria-label=${this.t.cancel} @click=${s}>✕</button>
          </div>
          <fieldset ?disabled=${!this._canWrite}>
            <label
              >${this.t.name}<input
                required
                maxlength="300"
                pattern=".*\\S.*"
                .value=${t.name}
                @input=${(r) => this._setProduct("name", r.target.value)}
            /></label>
            <div class="grid">
              ${_(e.list) ? l`<label
                    >${this.t.category}
                    <button type="button" class="cat-field" @click=${() => this._pickingCategory = "product"}>
                      ${m(i)}<span>${i?.name ?? this.t.noCategory}</span>
                    </button>
                  </label>` : d}
              <label
                >${this.t.stock}<input
                  required
                  type="number"
                  min="0"
                  max="1000000"
                  step="1"
                  .value=${t.stock}
                  @input=${(r) => this._setProduct("stock", r.target.value)}
              /></label>
            </div>
          </fieldset>
          ${this._canWrite ? l`<div class="row">
                <button class="btn primary" type="submit">${this.t.save}</button>
                <span class="grow"></span>
                <button class="btn danger" type="button" @click=${this._deleteProduct}>${this.t.delete}</button>
              </div>` : d}
        </form>
      </div>
    `;
  }
  _renderQuickAdd(t) {
    const e = this._quickCategoryOf(t), i = `${this.t.category}: ${e?.name ?? this.t.none}`;
    return l`
      <form class="quick" @submit=${this._quickAdd}>
        ${_(t.list) ? l`<button type="button" class="cat-btn" title=${i} aria-label=${i} @click=${() => this._pickingCategory = "quick"}>
              ${m(e)}
            </button>` : d}
        <input class="grow" name="title" placeholder=${t.list.type === "shopping" ? this.t.addProduct : this.t.addTask} autocomplete="off" />
        ${t.list.type === "shopping" ? l`
              <input class="qty" name="quantity" inputmode="decimal" placeholder=${this.t.qty} />
              <input class="unit" name="unit" placeholder=${this.t.unit} />
            ` : l`<input name="due" type="datetime-local" />`}
        <button class="btn primary" type="submit">${this.t.add}</button>
      </form>
    `;
  }
  _renderItem(t, e) {
    const i = t.status === "done", s = t.assignee_id ? e.members.find((r) => r.user_id === t.assignee_id) : void 0;
    return l`
      <li class=${i ? "done" : ""}>
        <button class="check ${i ? "on" : ""}" ?disabled=${!this._canWrite} @click=${() => this._toggle(t)} aria-label=${t.title}></button>
        <button class="main" @click=${() => this._edit(t)}>
          <span class="item-title">${t.title}</span>
          <span class="meta">
            ${t.product_id ? l`<ha-icon class="linked" icon="mdi:package-variant-closed" title=${this.t.linked}></ha-icon>` : d}
            ${e.list.type === "shopping" && (t.quantity !== null || t.unit) ? l`<span class="qty-label">${W(t.quantity, t.unit)}</span>` : d}
            ${e.list.type === "todo" && t.due_at ? l`<span class=${!i && U(t.due_at) ? "late" : ""}>${this._fmtDue(t.due_at)}</span>` : d}
            ${e.list.type === "todo" && t.priority ? l`<span class="prio p${t.priority}">${"!".repeat(t.priority)}</span>` : d}
            ${s ? l`<span class="who">${s.display_name}</span>` : d}
          </span>
        </button>
      </li>
    `;
  }
  _fmtDue(t) {
    const e = new Date(t), i = (a) => new Date(a.getFullYear(), a.getMonth(), a.getDate()).getTime(), s = Math.round((i(e) - i(/* @__PURE__ */ new Date())) / 864e5), n = e.getHours() === 0 && e.getMinutes() === 0 ? "" : ` ${e.toLocaleTimeString(this.hass.language, { hour: "2-digit", minute: "2-digit" })}`;
    return s === 0 ? this.t.today + n : s === 1 ? this.t.tomorrow + n : s === -1 ? this.t.yesterday + n : e.toLocaleDateString(this.hass.language, { day: "numeric", month: "short" }) + n;
  }
  _renderIconDialog(t) {
    const e = (i) => this._iconDialog = { ...t, value: i ?? "" };
    return l`
      <div class="backdrop" @click=${(i) => i.target === i.currentTarget && (this._iconDialog = void 0)}>
        <form class="dialog" @submit=${this._saveIcon}>
          <div class="dialog-head">
            <span>${this.t.listIcon}</span>
            <button type="button" class="icon-btn" @click=${() => this._iconDialog = void 0}>✕</button>
          </div>
          ${this._hasIconPicker ? l`<ha-icon-picker
                .hass=${this.hass}
                .value=${t.value}
                .placeholder=${O[t.type]}
                .label=${this.t.icon}
                @value-changed=${(i) => e(i.detail.value)}
              ></ha-icon-picker>` : l`<label
                >${this.t.icon}
                <div class="row">
                  <ha-icon icon=${t.value && lt.test(t.value) ? t.value : O[t.type]}></ha-icon>
                  <input
                    class="grow"
                    .value=${t.value}
                    placeholder=${O[t.type]}
                    @input=${(i) => e(i.target.value)}
                  />
                </div>
              </label>`}
          <div class="row">
            <button class="btn primary" type="submit">${this.t.save}</button>
            <span class="grow"></span>
            <button class="btn" type="button" @click=${() => e("")}>${this.t.defaultIcon}</button>
          </div>
        </form>
      </div>
    `;
  }
  _renderCategoryDialog(t) {
    const e = { edit: this._draft?.category_id, product: this._product?.category_id, quick: this._quickCategory }[this._pickingCategory ?? "quick"], i = t.categories.find((r) => r.id === e), s = () => this._pickingCategory = void 0;
    return l`
      <div class="backdrop" @click=${(r) => r.target === r.currentTarget && s()}>
        <div class="dialog" role="dialog" aria-label=${this.t.category}>
          <div class="dialog-head">
            <span>${this.t.category}</span>
            <button type="button" class="icon-btn" aria-label=${this.t.cancel} @click=${s}>✕</button>
          </div>
          <div class="cat-list" role="listbox" aria-label=${this.t.category}>
            ${[void 0, ...t.categories].map(
      (r) => l`<button type="button" class="cat-row" role="option" aria-selected=${r === i} @click=${() => this._pickCategory(r?.id ?? "")}>
                ${m(r)}<span class="grow">${r?.name ?? this.t.noCategory}</span>
                <span class="check ${r === i ? "on" : ""}"></span>
              </button>`
    )}
          </div>
        </div>
      </div>
    `;
  }
  _renderEditor() {
    const t = this._detail, e = this._draft, i = !this._canWrite, s = t.categories.find((a) => a.id === e.category_id), r = this._lists.filter((a) => a.type === t.list.type), n = (a) => (c) => this._set(a, c.target.value);
    return l`
      <div class="backdrop" @click=${(a) => a.target === a.currentTarget && (this._editing = void 0)}>
        <form class="dialog" @submit=${this._saveEdit}>
          <div class="dialog-head">
            <span>${this.t.edit}</span>
            <button type="button" class="icon-btn" @click=${() => this._editing = void 0}>✕</button>
          </div>
          <fieldset ?disabled=${i}>
            <label>${this.t.name}<input required .value=${e.title} @input=${n("title")} /></label>
            ${t.list.type === "shopping" ? l`
                  <div class="grid">
                    <label>${this.t.qty}<input inputmode="decimal" .value=${e.quantity} @input=${n("quantity")} /></label>
                    <label>${this.t.unit}<input .value=${e.unit} @input=${n("unit")} /></label>
                  </div>
                  <div class="grid">
                    ${_(t.list) ? l`<label
                          >${this.t.category}
                          <button type="button" class="cat-field" @click=${() => this._pickingCategory = "edit"}>
                            ${m(s)}<span>${s?.name ?? this.t.noCategory}</span>
                          </button>
                        </label>` : d}
                    <label
                      >${this.t.store}
                      <select @change=${n("store_id")}>
                        <option value="" ?selected=${!e.store_id}>—</option>
                        ${t.stores.map((a) => l`<option value=${a.id} ?selected=${a.id === e.store_id}>${a.name}</option>`)}
                      </select>
                    </label>
                  </div>
                  ${this._editing?.product_id ? l`<div class="muted small">${this.t.linked}</div>` : l`<label class="check-row"
                        ><input
                          type="checkbox"
                          .checked=${e.save_product}
                          @change=${(a) => this._set("save_product", a.target.checked)}
                        />${this.t.saveAsProduct}</label
                      >`}
                ` : l`
                  <label>${this.t.due}<input type="datetime-local" .value=${e.due} @input=${n("due")} /></label>
                  <div class="grid">
                    <label
                      >${this.t.priority}
                      <select @change=${(a) => this._set("priority", Number(a.target.value))}>
                        ${this.t.priorities.map((a, c) => l`<option value=${c} ?selected=${c === e.priority}>${a}</option>`)}
                      </select>
                    </label>
                    <label
                      >${this.t.person}
                      <select @change=${n("assignee_id")}>
                        <option value="" ?selected=${!e.assignee_id}>—</option>
                        ${t.members.map((a) => l`<option value=${a.user_id} ?selected=${a.user_id === e.assignee_id}>${a.display_name}</option>`)}
                      </select>
                    </label>
                  </div>
                `}
            <label>${this.t.notes}<textarea rows="3" .value=${e.notes} @input=${n("notes")}></textarea></label>
            ${r.length > 1 ? l`<label
                  >${this.t.list}
                  <select @change=${n("list_id")}>
                    ${r.map((a) => l`<option value=${a.id} ?selected=${a.id === e.list_id}>${a.name}</option>`)}
                  </select>
                </label>` : d}
          </fieldset>
          ${i ? d : l`<div class="row">
                <button class="btn primary" type="submit">${this.t.save}</button>
                <span class="grow"></span>
                <button class="btn danger" type="button" @click=${this._deleteEdit}>${this.t.delete}</button>
              </div>`}
        </form>
      </div>
    `;
  }
  static {
    this.styles = vt`
    :host {
      --om-accent: var(--primary-color);
      --om-muted: var(--secondary-text-color);
      --om-line: var(--divider-color, rgba(127, 127, 127, 0.25));
      --om-surface: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
    }
    ha-card {
      padding: 12px 0 8px;
      overflow: hidden;
      position: relative;
    }
    .head {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 16px 8px;
    }
    .title {
      font-size: 20px;
      font-weight: 500;
      flex: 1;
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .badge {
      font-size: 11px;
      color: var(--om-muted);
      border: 1px solid var(--om-line);
      border-radius: 99px;
      padding: 1px 8px;
    }
    .error {
      margin: 0 16px 8px;
      padding: 8px 10px;
      border-radius: 8px;
      color: var(--error-color);
      background: color-mix(in srgb, var(--error-color) 12%, transparent);
      font-size: 14px;
      cursor: pointer;
    }
    /* Nad treścią, żeby wiersze nie uciekały spod palca przy kolejnych dotknięciach. */
    .notice {
      position: fixed;
      left: 50%;
      bottom: 24px;
      transform: translateX(-50%);
      z-index: 10;
      width: max-content;
      max-width: calc(100vw - 32px);
      box-sizing: border-box;
      padding: 10px 14px;
      border-radius: 8px;
      color: var(--card-background-color, #fff);
      background: var(--primary-text-color);
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
      font-size: 14px;
      cursor: pointer;
    }
    .small {
      font-size: 13px;
    }
    .filter {
      display: flex;
      gap: 6px;
      padding: 0 16px 4px;
    }
    .filter .btn {
      padding: 4px 10px;
      font-size: 13px;
      color: var(--om-muted);
    }
    .filter .btn.on {
      background: var(--om-surface);
      color: var(--primary-text-color);
      border-color: var(--om-accent);
    }
    .btn:disabled {
      opacity: 0.5;
      cursor: default;
    }
    .product {
      padding: 0 12px 0 8px;
    }
    .product .main {
      padding-right: 8px;
    }
    .product output {
      min-width: 28px;
      text-align: center;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .product.missing output {
      color: var(--error-color);
    }
    .on-list {
      font-size: 13px;
      color: var(--om-muted);
    }
    .step {
      flex: none;
      display: grid;
      place-items: center;
      width: 36px;
      height: 36px;
      padding: 0;
      border: 1px solid var(--om-line);
      border-radius: 50%;
      background: transparent;
      font-size: 18px;
      line-height: 1;
      cursor: pointer;
    }
    .step:disabled {
      opacity: 0.4;
      cursor: default;
    }
    .step.cart {
      margin-left: 4px;
      border-color: transparent;
      color: var(--om-accent);
      --mdc-icon-size: 22px;
    }
    .linked {
      --mdc-icon-size: 16px;
    }
    .muted {
      color: var(--om-muted);
    }
    .pad {
      padding: 12px 16px;
    }
    .center {
      text-align: center;
    }
    button {
      font: inherit;
      color: inherit;
    }
    input,
    select,
    textarea {
      font: inherit;
      color: var(--primary-text-color);
      background: var(--card-background-color);
      border: 1px solid var(--om-line);
      border-radius: 8px;
      padding: 7px 9px;
      min-width: 0;
      box-sizing: border-box;
    }
    .btn {
      border: 1px solid var(--om-line);
      background: transparent;
      border-radius: 8px;
      padding: 7px 12px;
      cursor: pointer;
      font-weight: 500;
      white-space: nowrap;
    }
    .btn.primary {
      background: var(--om-accent);
      color: var(--text-primary-color, #fff);
      border-color: transparent;
    }
    .btn.danger {
      color: var(--error-color);
    }
    .icon-btn {
      border: 0;
      background: none;
      cursor: pointer;
      font-size: 22px;
      line-height: 1;
      padding: 2px 6px;
      color: var(--om-muted);
    }
    .link {
      border: 0;
      background: none;
      cursor: pointer;
      color: var(--om-muted);
      padding: 4px 0;
    }
    .row {
      display: flex;
      gap: 8px;
      align-items: center;
    }
    .grow {
      flex: 1;
    }
    .tiles {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
      gap: 8px;
      padding: 0 16px 8px;
    }
    .tile {
      display: flex;
      flex-direction: column;
      gap: 4px;
      align-items: flex-start;
      text-align: left;
      padding: 12px;
      min-height: 84px;
      border: 1px solid var(--om-line);
      border-radius: 12px;
      background: var(--om-surface);
      cursor: pointer;
    }
    .tile ha-icon,
    .list-icon,
    .list-icon ha-icon {
      color: var(--om-accent);
    }
    .icon-btn.list-icon {
      display: grid;
      place-items: center;
      padding: 4px;
      border-radius: 8px;
    }
    .icon-btn.list-icon:hover {
      background: var(--om-surface);
    }
    .name-row {
      width: 100%;
      gap: 4px;
    }
    .name-row input {
      min-width: 0;
    }
    .tile-name {
      font-weight: 500;
      margin-top: auto;
    }
    .tile-meta {
      font-size: 12px;
      color: var(--om-muted);
    }
    .tile.add {
      align-items: center;
      justify-content: center;
      color: var(--om-muted);
      border-style: dashed;
      background: transparent;
    }
    .new-list {
      cursor: default;
      gap: 6px;
    }
    .new-list input,
    .new-list select {
      width: 100%;
    }
    label.check-row {
      display: flex;
      flex-direction: row;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      cursor: pointer;
    }
    .new-list .check-row input {
      flex: none;
      width: auto;
    }
    .quick {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 0 16px 8px;
    }
    .quick .grow {
      flex: 1 1 160px;
    }
    .quick .qty {
      width: 64px;
    }
    .quick .unit {
      width: 56px;
    }
    .group {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 16px 2px;
      font-size: 12px;
      font-weight: 500;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--om-muted);
    }
    .group .cat-icon {
      width: 24px;
      height: 24px;
      font-size: 14px;
      --mdc-icon-size: 14px;
    }
    .cat-icon {
      flex: none;
      display: inline-grid;
      place-items: center;
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: var(--om-surface);
      color: var(--om-muted);
      font-family: "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif;
      font-size: 17px;
      line-height: 1;
      letter-spacing: 0;
      --mdc-icon-size: 18px;
    }
    .cat-btn {
      flex: none;
      display: grid;
      place-items: center;
      width: 36px;
      height: 36px;
      padding: 0;
      border: 1px solid var(--om-line);
      border-radius: 50%;
      background: var(--om-surface);
      cursor: pointer;
    }
    .cat-btn .cat-icon {
      background: none;
    }
    .cat-field {
      display: flex;
      align-items: center;
      gap: 6px;
      height: 36px;
      padding: 0 8px 0 4px;
      min-width: 0;
      text-align: left;
      color: var(--primary-text-color);
      background: var(--card-background-color);
      border: 1px solid var(--om-line);
      border-radius: 8px;
      cursor: pointer;
    }
    .cat-field .cat-icon {
      width: 26px;
      height: 26px;
      font-size: 15px;
    }
    .cat-field > span:last-child {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .cat-list {
      max-height: 60vh;
      overflow: auto;
    }
    .cat-row {
      display: flex;
      align-items: center;
      gap: 10px;
      width: 100%;
      padding: 7px 4px;
      border: 0;
      border-top: 1px solid var(--om-line);
      background: none;
      text-align: left;
      cursor: pointer;
    }
    .cat-row:first-child {
      border-top: 0;
    }
    .cat-row:hover {
      background: var(--om-surface);
    }
    .group.overdue {
      color: var(--error-color);
    }
    ul {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: flex;
      align-items: center;
      gap: 4px;
      padding-left: 16px;
      border-top: 1px solid var(--om-line);
    }
    ul li:first-child {
      border-top: 0;
    }
    .check {
      flex: none;
      width: 20px;
      height: 20px;
      border-radius: 50%;
      border: 2px solid var(--om-muted);
      background: transparent;
      cursor: pointer;
      padding: 0;
    }
    .check.on {
      background: var(--om-accent);
      border-color: var(--om-accent);
    }
    .check:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .main {
      flex: 1;
      min-width: 0;
      display: flex;
      flex-wrap: wrap;
      gap: 4px 10px;
      align-items: baseline;
      border: 0;
      background: none;
      text-align: left;
      cursor: pointer;
      padding: 10px 16px 10px 8px;
    }
    .item-title {
      overflow-wrap: anywhere;
    }
    li.done .item-title {
      text-decoration: line-through;
      color: var(--om-muted);
    }
    .meta {
      display: flex;
      gap: 8px;
      margin-left: auto;
      font-size: 13px;
      color: var(--om-muted);
    }
    .qty-label {
      font-weight: 500;
      color: var(--primary-text-color);
    }
    .late {
      color: var(--error-color);
      font-weight: 500;
    }
    .prio {
      font-weight: 700;
    }
    .prio.p3 {
      color: var(--error-color);
    }
    .prio.p2 {
      color: var(--warning-color, #e0a557);
    }
    .who {
      background: var(--om-surface);
      border-radius: 99px;
      padding: 0 7px;
    }
    .done-head {
      display: flex;
      justify-content: space-between;
      padding: 8px 16px 0;
    }
    .backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.45);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 9;
      overflow: auto;
    }
    .dialog {
      width: 100%;
      max-width: 440px;
      background: var(--card-background-color);
      border-radius: 12px;
      padding: 12px 16px 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
    }
    .dialog-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 500;
      font-size: 17px;
    }
    fieldset {
      border: 0;
      padding: 0;
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-width: 0;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12px;
      color: var(--om-muted);
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
  `;
  }
}
customElements.get("ourmatters-card") || customElements.define("ourmatters-card", Kt);
function Qt(o, t) {
  if (!t.startsWith("todo.")) return null;
  const { list_id: e, entry_id: i } = o.states[t]?.attributes ?? {};
  return typeof e != "string" || typeof i != "string" ? null : { config: { type: "custom:ourmatters-card", ...Object.entries(o.states).some(
    ([r, n]) => r.startsWith("todo.") && n.attributes.list_id && n.attributes.entry_id && n.attributes.entry_id !== i
  ) ? { entry_id: i } : {}, list: e } };
}
window.customCards = window.customCards || [];
window.customCards.some((o) => o.type === "ourmatters-card") || window.customCards.push({
  type: "ourmatters-card",
  name: "OurMatters",
  description: "Listy zakupów i zadań OurMatters z edycją pozycji.",
  preview: !0,
  documentationURL: "https://github.com/mstachyra/ourmatters-home-assistant",
  getEntitySuggestion: Qt
});
console.info(`%c ourmatters-card %c ${Ft} `, "background:#2f6f4f;color:#fff;border-radius:3px 0 0 3px", "background:#ddd;color:#333;border-radius:0 3px 3px 0");
