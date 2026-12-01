#!/usr/bin/env python3
"""
compile_option_c.py — Lossless Single-File Release Compiler for Option C
Produces: hindi-bengali-varnamala-v4-optionC.html (Windows + Android Offline)

Usage (Windows PowerShell / CMD):
    python compile_option_c.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

BASE_FILE = Path("hindi-bengali-varnamala-v3-optionB.html")
PART_C1 = Path("partC1-core.html")
PART_C2 = Path("partC2-wordbook-search.html")
PART_C3A = Path("partC3a-tracing-hi.html")
PART_C3B = Path("partC3b-tracing-bn.html")
PART_C4 = Path("partC4-audio-studio.html")
PART_C5 = Path("partC5-tour.html")
SURVIVAL_PACK_JSON = Path("survival_audio_pack.json")
OUT_FILE = Path("hindi-bengali-varnamala-v4-optionC.html")

HEADER_SEARCH_BTN = (
    '        <button type="button" class="btn btn-outline v3c-header-search-btn" '
    'id="v3c-global-search-btn" aria-label="Search everything" '
    'title="Search everything (Ctrl+K)">🔍</button>\n'
)

NEW_STUDIO_TABS = """          <button type="button" class="v2b-studio-tab" role="tab" id="v3c-tab-tracing" data-v3c-tab="tracing" aria-selected="false" aria-controls="v2b-panel-tracing">
            <span class="v2b-tab-icon" aria-hidden="true">✍️</span>
            <span class="v2b-tab-label" data-v3c-i18n="tabTracing">Tracing</span>
          </button>
          <button type="button" class="v2b-studio-tab" role="tab" id="v3c-tab-wordbook" data-v3c-tab="wordbook" aria-selected="false" aria-controls="v2b-panel-wordbook">
            <span class="v2b-tab-icon" aria-hidden="true">⭐</span>
            <span class="v2b-tab-label" data-v3c-i18n="tabWordbook">Wordbook</span>
            <span class="v2b-tab-badge" id="v3c-wordbook-badge" hidden>0</span>
          </button>
          <button type="button" class="v2b-studio-tab" role="tab" id="v3c-tab-audio" data-v3c-tab="audio" aria-selected="false" aria-controls="v2b-panel-audio">
            <span class="v2b-tab-icon" aria-hidden="true">🎙️</span>
            <span class="v2b-tab-label" data-v3c-i18n="tabAudio">Audio Studio</span>
          </button>"""

NEW_STUDIO_PANELS = """          <div class="v2b-studio-panel v3c-root" role="tabpanel" id="v2b-panel-tracing" aria-labelledby="v3c-tab-tracing" hidden></div>
          <div class="v2b-studio-panel v3c-root" role="tabpanel" id="v2b-panel-wordbook" aria-labelledby="v3c-tab-wordbook" hidden></div>
          <div class="v2b-studio-panel v3c-root" role="tabpanel" id="v2b-panel-audio" aria-labelledby="v3c-tab-audio" hidden></div>"""

V3C_CORE_SCRIPT = r"""<script id="v3c-core">
/* === OPTION C — PART C1: CORE STORE, BOOKMARKS API, TRACING PROGRESS & 3-TIER BACKUP HOOK === */
(function (window, document) {
  'use strict';

  var V2 = (window.VarnamalaV2 = window.VarnamalaV2 || {});
  var C = (V2.C = V2.C || {});
  if (C.__coreLoaded) return;
  C.__coreLoaded = true;

  var STORAGE_KEY_C = 'varnamala_v2c_data';
  var VALID_DIRS = { 'bn-hi': true, 'hi-bn': true };
  var VALID_TYPES = {
    letter: true, vocab: true, grammar: true,
    sentence: true, flashcard: true, chapter: true
  };
  var DEFAULT_TAGS = ['Hard', 'Daily', 'Exam', 'Grammar'];

  var COPY = {
    en: { save: 'Save to Wordbook', saved: 'Saved in Wordbook', flashSave: 'Bookmark Card', flashSaved: 'Card Saved' },
    hi: { save: 'शब्दकोश में सहेजें', saved: 'शब्दकोश में सहेजा गया', flashSave: 'कार्ड बुकमार्क करें', flashSaved: 'कार्ड सहेजा गया' },
    bn: { save: 'ওয়ার্ডবুকে সংরক্ষণ করুন', saved: 'ওয়ার্ডবুকে সংরক্ষিত', flashSave: 'কার্ড বুকমার্ক করুন', flashSaved: 'কার্ড সংরক্ষিত' }
  };

  var memoryFallbackC = null;
  var listeners = [];
  var observersInstalled = false;
  var syncScheduled = false;

  function getDirection() {
    try {
      if (V2.bridge && typeof V2.bridge.getDirection === 'function') {
        return V2.bridge.getDirection() === 'hi-bn' ? 'hi-bn' : 'bn-hi';
      }
    } catch (_) {}
    var sel = document.getElementById('learningSelect');
    return (sel && sel.value === 'bn') ? 'hi-bn' : 'bn-hi';
  }

  function resolveDir(dir) {
    if (VALID_DIRS[dir]) return dir;
    if (dir === 'hi') return 'bn-hi';
    if (dir === 'bn') return 'hi-bn';
    return getDirection();
  }

  function isDirArg(val) {
    return val === 'bn-hi' || val === 'hi-bn' || val === 'hi' || val === 'bn';
  }

  function getUiLang() {
    try {
      if (V2.bridge && typeof V2.bridge.getUiLang === 'function') {
        var l = V2.bridge.getUiLang();
        if (COPY[l]) return l;
      }
    } catch (_) {}
    var sel = document.getElementById('languageSelect');
    return (sel && COPY[sel.value]) ? sel.value : 'en';
  }

  function t(key) {
    var dict = COPY[getUiLang()] || COPY.en;
    return dict[key] || COPY.en[key] || key;
  }

  function deepClone(obj) {
    try { return JSON.parse(JSON.stringify(obj)); } catch (_) { return createDefaultState(); }
  }

  function cleanStr(val, maxLen) {
    var s = String(val == null ? '' : val).trim();
    return (maxLen && s.length > maxLen) ? s.slice(0, maxLen) : s;
  }

  function normalizeTag(tag) {
    return cleanStr(tag, 32).replace(/\s+/g, ' ');
  }

  function dedupeStrings(arr, maxItems) {
    var out = [], seen = {};
    if (!Array.isArray(arr)) return out;
    for (var i = 0; i < arr.length; i++) {
      var v = normalizeTag(arr[i]);
      if (!v) continue;
      var low = v.toLowerCase();
      if (!seen[low]) {
        seen[low] = true;
        out.push(v);
        if (maxItems && out.length >= maxItems) break;
      }
    }
    return out;
  }

  function normalizeType(rawType) {
    var s = String(rawType || '').toLowerCase();
    if (VALID_TYPES[s]) return s;
    if (/letter|vowel|consonant/.test(s)) return 'letter';
    if (/grammar|tip/.test(s)) return 'grammar';
    if (/sentence/.test(s)) return 'sentence';
    if (/flash/.test(s)) return 'flashcard';
    if (/chapter/.test(s)) return 'chapter';
    return 'vocab';
  }

  function createDefaultState() {
    return {
      version: 1,
      bookmarks: { 'bn-hi': {}, 'hi-bn': {} },
      traced: { 'bn-hi': {}, 'hi-bn': {} },
      customTags: DEFAULT_TAGS.slice(),
      audioPractised: { 'bn-hi': [], 'hi-bn': [] }
    };
  }

  function sanitizeBookmark(raw, fallbackId) {
    if (typeof raw === 'string') {
      var strId = cleanStr(raw, 160);
      if (!strId) return null;
      raw = { id: strId, type: 'vocab', title: strId };
    }
    if (!raw || typeof raw !== 'object') return null;
    var id = cleanStr(raw.id || raw.itemId || fallbackId, 160);
    if (!id) return null;
    var title = cleanStr(raw.title || raw.hi || raw.bn || id, 220);
    if (!title) return null;
    var now = Date.now();
    var createdAt = Number(raw.createdAt);
    var updatedAt = Number(raw.updatedAt);

    var rec = {
      id: id,
      type: normalizeType(raw.type || raw.category),
      title: title,
      note: cleanStr(raw.note, 800),
      tags: dedupeStrings(raw.tags, 12),
      createdAt: isFinite(createdAt) && createdAt > 0 ? createdAt : now,
      updatedAt: isFinite(updatedAt) && updatedAt > 0 ? updatedAt : now
    };

    var sub = cleanStr(raw.subtitle || raw.english, 280);
    if (sub) rec.subtitle = sub;
    if (raw.hi) rec.hi = cleanStr(raw.hi, 220);
    if (raw.bn) rec.bn = cleanStr(raw.bn, 220);
    var pron = cleanStr(raw.pron || raw.roman, 180);
    if (pron) rec.pron = pron;
    if (raw.audioText) rec.audioText = cleanStr(raw.audioText, 240);
    if (raw.audioLang) {
      var al = String(raw.audioLang).toLowerCase();
      rec.audioLang = al.indexOf('bn') === 0 ? 'bn' : (al.indexOf('hi') === 0 ? 'hi' : cleanStr(al, 8));
    }
    if (raw.sourceRef && typeof raw.sourceRef === 'object') {
      var ref = {};
      if (raw.sourceRef.sectionId) ref.sectionId = cleanStr(raw.sourceRef.sectionId, 80);
      if (raw.sourceRef.chapterId != null && isFinite(Number(raw.sourceRef.chapterId))) {
        ref.chapterId = Number(raw.sourceRef.chapterId);
      }
      if (raw.sourceRef.tabId) ref.tabId = cleanStr(raw.sourceRef.tabId, 40);
      if (Object.keys(ref).length) rec.sourceRef = ref;
    }
    return rec;
  }

  function sanitizeTracedEntry(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var count = Math.max(0, parseInt(raw.count, 10) || 0);
    var last = Number(raw.lastPractised);
    return {
      count: count,
      lastPractised: isFinite(last) && last > 0 ? last : Date.now(),
      mastered: Boolean(raw.mastered)
    };
  }

  function sanitizeState(raw) {
    var base = createDefaultState();
    if (!raw || typeof raw !== 'object') return base;
    ['bn-hi', 'hi-bn'].forEach(function (dir) {
      var srcBm = raw.bookmarks && raw.bookmarks[dir];
      if (srcBm && typeof srcBm === 'object') {
        Object.keys(srcBm).forEach(function (k) {
          var cleanBm = sanitizeBookmark(srcBm[k], k);
          if (cleanBm) base.bookmarks[dir][cleanBm.id] = cleanBm;
        });
      }
      var srcTr = raw.traced && raw.traced[dir];
      if (srcTr && typeof srcTr === 'object') {
        Object.keys(srcTr).forEach(function (ch) {
          var key = cleanStr(ch, 12);
          var cleanTr = sanitizeTracedEntry(srcTr[ch]);
          if (key && cleanTr) base.traced[dir][key] = cleanTr;
        });
      }
      var srcAp = raw.audioPractised && raw.audioPractised[dir];
      if (Array.isArray(srcAp)) {
        base.audioPractised[dir] = dedupeStrings(srcAp, 400);
      }
    });
    var mergedTags = DEFAULT_TAGS.concat(Array.isArray(raw.customTags) ? raw.customTags : []);
    base.customTags = dedupeStrings(mergedTags, 30);
    return base;
  }

  function mergeStates(existing, incoming) {
    var cur = sanitizeState(existing);
    var inc = sanitizeState(incoming);
    var out = createDefaultState();

    ['bn-hi', 'hi-bn'].forEach(function (dir) {
      var bmOut = deepClone(cur.bookmarks[dir]);
      Object.keys(inc.bookmarks[dir]).forEach(function (id) {
        var bNew = inc.bookmarks[dir][id];
        var bOld = bmOut[id];
        if (!bOld) {
          bmOut[id] = deepClone(bNew);
        } else {
          var newer = (bNew.updatedAt || 0) >= (bOld.updatedAt || 0) ? bNew : bOld;
          var older = newer === bNew ? bOld : bNew;
          var merged = deepClone(newer);
          merged.tags = dedupeStrings((bOld.tags || []).concat(bNew.tags || []), 12);
          if (!merged.note && older.note) merged.note = older.note;
          merged.createdAt = Math.min(bOld.createdAt || Date.now(), bNew.createdAt || Date.now());
          merged.updatedAt = Math.max(bOld.updatedAt || 0, bNew.updatedAt || 0);
          bmOut[id] = merged;
        }
      });
      out.bookmarks[dir] = bmOut;

      var trOut = deepClone(cur.traced[dir]);
      Object.keys(inc.traced[dir]).forEach(function (ch) {
        var tNew = inc.traced[dir][ch];
        var tOld = trOut[ch];
        if (!tOld) {
          trOut[ch] = deepClone(tNew);
        } else {
          trOut[ch] = {
            count: Math.max(tOld.count || 0, tNew.count || 0),
            lastPractised: Math.max(tOld.lastPractised || 0, tNew.lastPractised || 0),
            mastered: Boolean(tOld.mastered || tNew.mastered)
          };
        }
      });
      out.traced[dir] = trOut;
      out.audioPractised[dir] = dedupeStrings((cur.audioPractised[dir] || []).concat(inc.audioPractised[dir] || []), 400);
    });
    out.customTags = dedupeStrings(cur.customTags.concat(inc.customTags), 30);
    return out;
  }

  function loadState() {
    try {
      if (typeof window.localStorage !== 'undefined') {
        var raw = window.localStorage.getItem(STORAGE_KEY_C);
        if (raw) {
          var clean = sanitizeState(JSON.parse(raw));
          memoryFallbackC = clean;
          return deepClone(clean);
        }
      }
    } catch (_) {}
    if (!memoryFallbackC) memoryFallbackC = createDefaultState();
    return deepClone(memoryFallbackC);
  }

  function emitChange(stateSnapshot) {
    for (var i = 0; i < listeners.length; i++) {
      try { listeners[i](deepClone(stateSnapshot)); } catch (_) {}
    }
    try { window.dispatchEvent(new CustomEvent('v3cChange', { detail: deepClone(stateSnapshot) })); } catch (_) {}
    scheduleBookmarkSync();
  }

  function saveState(nextState) {
    var clean = sanitizeState(nextState);
    memoryFallbackC = clean;
    try {
      if (typeof window.localStorage !== 'undefined') {
        window.localStorage.setItem(STORAGE_KEY_C, JSON.stringify(clean));
      }
    } catch (_) {}
    emitChange(clean);
    return deepClone(clean);
  }

  var store = {
    KEY: STORAGE_KEY_C,
    load: loadState,
    save: saveState,
    onChange: function (fn) {
      if (typeof fn !== 'function') return function () {};
      listeners.push(fn);
      return function () {
        var idx = listeners.indexOf(fn);
        if (idx !== -1) listeners.splice(idx, 1);
      };
    },
    resetOptionCStats: function () {
      try { if (typeof window.localStorage !== 'undefined') window.localStorage.removeItem(STORAGE_KEY_C); } catch (_) {}
      return saveState(createDefaultState());
    },
    recordAudioPractised: function (dir, itemId) {
      var d = resolveDir(dir);
      var id = cleanStr(itemId, 160);
      if (!id) return false;
      var st = loadState();
      if (st.audioPractised[d].indexOf(id) === -1) {
        st.audioPractised[d].push(id);
        saveState(st);
      }
      try {
        if (V2.B && V2.B.store && typeof V2.B.store.recordActivity === 'function') {
          V2.B.store.recordActivity();
        }
      } catch (_) {}
      return true;
    }
  };

  /* 3-Tier Backup Wrapper (in-place on VarnamalaV2.B.store so Part 5 Dashboard keeps its reference) */
  function installBackupBridge() {
    var bStore = V2.B && V2.B.store;
    if (!bStore) return;

    if (typeof bStore.exportAllProgress === 'function' && !bStore.exportAllProgress.__v3cWrapped) {
      var origExport = bStore.exportAllProgress;
      var wrappedExport = function () {
        var payload = origExport.apply(bStore, arguments);
        if (payload && typeof payload === 'object') {
          payload.optionC = loadState();
        }
        return payload;
      };
      wrappedExport.__v3cWrapped = true;
      bStore.exportAllProgress = wrappedExport;
    }

    if (typeof bStore.importAllProgress === 'function' && !bStore.importAllProgress.__v3cWrapped) {
      var origImport = bStore.importAllProgress;
      var wrappedImport = function (payload, mode) {
        var parsed = payload;
        if (typeof payload === 'string') {
          try { parsed = JSON.parse(payload); } catch (_) { return origImport.apply(bStore, arguments); }
        }
        var res = origImport.call(bStore, parsed, mode);
        if (res === false || (res && typeof res === 'object' && res.ok === false)) return res;

        var optC = null;
        if (parsed && typeof parsed === 'object') {
          if (parsed.optionC && typeof parsed.optionC === 'object') optC = parsed.optionC;
          else if (parsed.data && typeof parsed.data === 'object' && parsed.data.optionC && typeof parsed.data.optionC === 'object') optC = parsed.data.optionC;
        }
        if (optC) {
          var safeMode = mode === 'merge' ? 'merge' : 'replace';
          var nextC = safeMode === 'merge' ? mergeStates(loadState(), optC) : sanitizeState(optC);
          saveState(nextC);
        }
        return res;
      };
      wrappedImport.__v3cWrapped = true;
      bStore.importAllProgress = wrappedImport;
    }
  }

  /* Polymorphic Bookmarks API (accepts canonical (dir, ...) AND shorthand (...)) */
  var bookmarks = {
    toggle: function (a, b) {
      var d, itemObj;
      if (arguments.length === 1 || (!isDirArg(a) && b === undefined)) {
        d = getDirection();
        itemObj = a;
      } else {
        d = resolveDir(a);
        itemObj = b;
      }
      var clean = sanitizeBookmark(itemObj);
      if (!clean) return false;
      var st = loadState();
      if (st.bookmarks[d][clean.id]) {
        delete st.bookmarks[d][clean.id];
        saveState(st);
        return false;
      }
      clean.createdAt = Date.now();
      clean.updatedAt = clean.createdAt;
      st.bookmarks[d][clean.id] = clean;
      saveState(st);
      return true;
    },

    has: function (a, b) {
      var d = (arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? getDirection() : resolveDir(a);
      var key = cleanStr((arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? a : b, 160);
      if (!key) return false;
      var st = loadState();
      return Boolean(st.bookmarks[d] && st.bookmarks[d][key]);
    },

    get: function (a, b) {
      var d = (arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? getDirection() : resolveDir(a);
      var key = cleanStr((arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? a : b, 160);
      if (!key) return null;
      var st = loadState();
      return (st.bookmarks[d] && st.bookmarks[d][key]) ? deepClone(st.bookmarks[d][key]) : null;
    },

    list: function (dir) {
      var d = resolveDir(dir);
      var st = loadState();
      var bucket = st.bookmarks[d] || {};
      return Object.keys(bucket)
        .map(function (k) { return deepClone(bucket[k]); })
        .sort(function (x, y) { return (y.updatedAt || 0) - (x.updatedAt || 0); });
    },

    setNote: function (a, b, c) {
      var d, key, noteText;
      if (arguments.length === 2 || (!isDirArg(a) && c === undefined)) {
        d = getDirection(); key = cleanStr(a, 160); noteText = b;
      } else {
        d = resolveDir(a); key = cleanStr(b, 160); noteText = c;
      }
      if (!key) return null;
      var st = loadState();
      var rec = st.bookmarks[d] && st.bookmarks[d][key];
      if (!rec) return null;
      rec.note = cleanStr(noteText, 800);
      rec.updatedAt = Date.now();
      saveState(st);
      return deepClone(rec);
    },

    setTags: function (a, b, c) {
      var d, key, tagsArray;
      if (arguments.length === 2 || (!isDirArg(a) && c === undefined)) {
        d = getDirection(); key = cleanStr(a, 160); tagsArray = b;
      } else {
        d = resolveDir(a); key = cleanStr(b, 160); tagsArray = c;
      }
      if (!key) return null;
      var st = loadState();
      var rec = st.bookmarks[d] && st.bookmarks[d][key];
      if (!rec) return null;
      rec.tags = dedupeStrings(tagsArray, 12);
      rec.updatedAt = Date.now();
      st.customTags = dedupeStrings(st.customTags.concat(rec.tags), 30);
      saveState(st);
      return deepClone(rec);
    },

    addCustomTag: function (tag) {
      var clean = normalizeTag(tag);
      if (!clean) return loadState().customTags;
      var st = loadState();
      var next = dedupeStrings(st.customTags.concat([clean]), 30);
      if (next.length !== st.customTags.length) {
        st.customTags = next;
        saveState(st);
      }
      return next;
    },

    getAvailableTags: function () {
      return loadState().customTags;
    },

    remove: function (a, b) {
      var d = (arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? getDirection() : resolveDir(a);
      var key = cleanStr((arguments.length === 1 || (!isDirArg(a) && b === undefined)) ? a : b, 160);
      if (!key) return false;
      var st = loadState();
      if (!st.bookmarks[d] || !st.bookmarks[d][key]) return false;
      delete st.bookmarks[d][key];
      saveState(st);
      return true;
    }
  };

  var tracing = {
    markPractised: function (dir, ch, mastered) {
      var d = resolveDir(dir);
      var key = cleanStr(ch, 12);
      if (!key) return null;
      var st = loadState();
      var prev = st.traced[d][key] || { count: 0, lastPractised: 0, mastered: false };
      var next = {
        count: (prev.count || 0) + 1,
        lastPractised: Date.now(),
        mastered: typeof mastered === 'boolean' ? mastered : Boolean(prev.mastered)
      };
      st.traced[d][key] = next;
      saveState(st);
      try {
        if (V2.B && V2.B.store && typeof V2.B.store.recordActivity === 'function') {
          V2.B.store.recordActivity();
        }
      } catch (_) {}
      return deepClone(next);
    },

    isMastered: function (dir, ch) {
      var d = resolveDir(dir);
      var key = cleanStr(ch, 12);
      if (!key) return false;
      var st = loadState();
      return Boolean(st.traced[d] && st.traced[d][key] && st.traced[d][key].mastered);
    },

    getStats: function (dir) {
      var d = resolveDir(dir);
      var st = loadState();
      var bucket = st.traced[d] || {};
      var keys = Object.keys(bucket);
      var masteredCount = 0;
      for (var i = 0; i < keys.length; i++) {
        if (bucket[keys[i]] && bucket[keys[i]].mastered) masteredCount++;
      }
      return { practisedCount: keys.length, masteredCount: masteredCount };
    }
  };

  /* Non-destructive ☆/★ inline bookmark hooks */
  function createStarButton(getItemFn, opts) {
    opts = opts || {};
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'v3c-star-btn' + (opts.extraClass ? ' ' + opts.extraClass : '');
    btn.setAttribute('data-no-speech', 'true');
    btn.setAttribute('data-v3c-star', 'true');

    var iconSpan = document.createElement('span');
    iconSpan.setAttribute('aria-hidden', 'true');
    iconSpan.textContent = '☆';
    btn.appendChild(iconSpan);

    var labelSpan = null;
    if (opts.withLabel) {
      labelSpan = document.createElement('span');
      labelSpan.className = 'v3c-star-label';
      btn.appendChild(labelSpan);
    }

    function updateVisual() {
      var dir = getDirection();
      var item = null;
      try { item = getItemFn(); } catch (_) {}
      var saved = Boolean(item && item.id && bookmarks.has(dir, item.id));
      btn.classList.toggle('v3c-is-saved', saved);
      btn.setAttribute('aria-pressed', saved ? 'true' : 'false');
      iconSpan.textContent = saved ? '★' : '☆';
      var lbl = opts.withLabel ? (saved ? t('flashSaved') : t('flashSave')) : (saved ? t('saved') : t('save'));
      btn.title = lbl;
      btn.setAttribute('aria-label', lbl);
      if (labelSpan) labelSpan.textContent = lbl;
    }

    btn.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      var item = null;
      try { item = getItemFn(); } catch (_) {}
      if (!item || !item.id) return;
      bookmarks.toggle(getDirection(), item);
      updateVisual();
    });

    btn.__v3cSync = updateVisual;
    updateVisual();
    return btn;
  }

  function enhanceAlphabetTable(tbodyId, sectionId, kind) {
    var tbody = document.getElementById(tbodyId);
    if (!tbody) return;
    var rows = tbody.querySelectorAll('tr');
    for (var i = 0; i < rows.length; i++) {
      var tr = rows[i];
      if (tr.querySelector('[data-v3c-star]')) continue;
      var hiCell = tr.querySelector('.hindi-cell');
      var bnCell = tr.querySelector('.script-cell');
      var pronCell = tr.querySelector('.roman-cell');
      var noteCell = tr.querySelector('.note-cell');
      if (!hiCell || !bnCell || !noteCell) continue;

      var hi = cleanStr(hiCell.textContent, 40);
      var bn = cleanStr(bnCell.textContent, 40);
      var pron = pronCell ? cleanStr(pronCell.textContent, 80) : '';
      var noteText = cleanStr(noteCell.textContent, 240);

      var inner = document.createElement('div');
      inner.className = 'v3c-note-cell-inner';
      var textWrap = document.createElement('span');
      textWrap.className = 'v3c-note-cell-text';
      while (noteCell.firstChild) textWrap.appendChild(noteCell.firstChild);
      inner.appendChild(textWrap);

      var btn = createStarButton((function (h, b, p, n, sec, knd) {
        return function () {
          var dir = getDirection();
          var target = dir === 'hi-bn' ? b : h;
          var peer = dir === 'hi-bn' ? h : b;
          return {
            id: 'letter:' + knd + ':' + h + ':' + b,
            type: 'letter',
            title: target + '  ⇄  ' + peer,
            subtitle: n, hi: h, bn: b, pron: p,
            audioText: target, audioLang: dir === 'hi-bn' ? 'bn' : 'hi',
            sourceRef: { sectionId: sec }
          };
        };
      })(hi, bn, pron, noteText, sectionId, kind));

      inner.appendChild(btn);
      noteCell.appendChild(inner);
    }
  }

  function enhanceSentenceTable() {
    var tbody = document.getElementById('sentenceRows');
    if (!tbody) return;
    var rows = tbody.querySelectorAll('tr');
    for (var i = 0; i < rows.length; i++) {
      var tr = rows[i];
      if (tr.querySelector('[data-v3c-star]')) continue;
      var meanCell = tr.querySelector('.meaning');
      var hiCell = tr.querySelector('.hindi-cell');
      var bnCell = tr.querySelector('.script-cell');
      var noteCell = tr.querySelector('.note-cell');
      if (!hiCell || !bnCell || !noteCell) continue;

      var meaning = meanCell ? cleanStr(meanCell.textContent, 160) : '';
      var hi = cleanStr(hiCell.textContent, 200);
      var bn = cleanStr(bnCell.textContent, 200);

      var inner = document.createElement('div');
      inner.className = 'v3c-note-cell-inner';
      var textWrap = document.createElement('span');
      textWrap.className = 'v3c-note-cell-text';
      while (noteCell.firstChild) textWrap.appendChild(noteCell.firstChild);
      inner.appendChild(textWrap);

      var btn = createStarButton((function (idx, m, h, b) {
        return function () {
          var dir = getDirection();
          var target = dir === 'hi-bn' ? b : h;
          return {
            id: 'sentence:ex:' + idx + ':' + h.slice(0, 18),
            type: 'sentence', title: target, subtitle: m, hi: h, bn: b,
            audioText: target, audioLang: dir === 'hi-bn' ? 'bn' : 'hi',
            sourceRef: { sectionId: 'sentences' }
          };
        };
      })(i, meaning, hi, bn));

      inner.appendChild(btn);
      noteCell.appendChild(inner);
    }
  }

  function enhanceGrammarCards() {
    var host = document.getElementById('tipGroups');
    if (!host) return;
    var cards = host.querySelectorAll('.tip-card');
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      if (card.querySelector('[data-v3c-star]')) continue;
      var numEl = card.querySelector('.tip-number');
      var h4 = card.querySelector('h4');
      var pEl = card.querySelector('p');
      var exEl = card.querySelector('.example');
      if (!h4) continue;

      var headText = cleanStr(h4.textContent, 160);
      var bodyText = pEl ? cleanStr(pEl.textContent, 240) : '';
      var exText = exEl ? cleanStr(exEl.textContent, 160) : '';
      var numTxt = numEl ? cleanStr(numEl.textContent, 8) : String(i + 1);

      var btn = createStarButton((function (idx, nStr, hd, bd, ex) {
        return function () {
          var dir = getDirection();
          return {
            id: 'grammar:' + dir + ':' + idx + ':' + nStr,
            type: 'grammar', title: hd,
            subtitle: bd + (ex ? ' · ' + ex : ''),
            sourceRef: { sectionId: 'grammar' }
          };
        };
      })(i, numTxt, headText, bodyText, exText));

      if (numEl && numEl.parentNode === card) {
        var row = document.createElement('div');
        row.className = 'v3c-tip-head-row';
        card.insertBefore(row, numEl);
        row.appendChild(numEl);
        row.appendChild(btn);
      } else {
        card.insertBefore(btn, card.firstChild);
      }
    }
  }

  function lookupLetterPairFromTables(glyph) {
    var g = cleanStr(glyph, 24);
    if (!g) return null;
    var tbodies = ['vowelRows', 'consonantRows'];
    for (var tIdx = 0; tIdx < tbodies.length; tIdx++) {
      var tb = document.getElementById(tbodies[tIdx]);
      if (!tb) continue;
      var rows = tb.querySelectorAll('tr');
      for (var r = 0; r < rows.length; r++) {
        var hc = rows[r].querySelector('.hindi-cell');
        var bc = rows[r].querySelector('.script-cell');
        var pc = rows[r].querySelector('.roman-cell');
        var hi = hc ? cleanStr(hc.textContent, 40) : '';
        var bn = bc ? cleanStr(bc.textContent, 40) : '';
        if (hi === g || bn === g) {
          return { hi: hi, bn: bn, pron: pc ? cleanStr(pc.textContent, 80) : '' };
        }
      }
    }
    return null;
  }

  function enhanceFlashcardArea() {
    var actions = document.querySelector('#practice .practice-actions');
    if (!actions || document.getElementById('v3c-flash-star')) return;
    var btn = createStarButton(function () {
      var letterEl = document.getElementById('flashLetter');
      var promptEl = document.getElementById('flashPrompt');
      var rawGlyph = letterEl ? cleanStr(letterEl.textContent, 40) : '';
      if (!rawGlyph) return null;
      var dir = getDirection();
      var found = lookupLetterPairFromTables(rawGlyph);
      var hi = found ? found.hi : (dir === 'bn-hi' ? rawGlyph : '');
      var bn = found ? found.bn : (dir === 'hi-bn' ? rawGlyph : '');
      var pron = found ? found.pron : (promptEl ? cleanStr(promptEl.textContent, 80) : '');
      var target = dir === 'hi-bn' ? (bn || rawGlyph) : (hi || rawGlyph);
      var peer = dir === 'hi-bn' ? hi : bn;
      return {
        id: 'flashcard:' + (hi || rawGlyph) + ':' + (bn || rawGlyph),
        type: 'flashcard',
        title: peer ? (target + '  ⇄  ' + peer) : target,
        subtitle: pron, hi: hi, bn: bn, pron: pron,
        audioText: target, audioLang: dir === 'hi-bn' ? 'bn' : 'hi',
        sourceRef: { sectionId: 'practice' }
      };
    }, { withLabel: true });
    btn.id = 'v3c-flash-star';
    actions.appendChild(btn);
  }

  function syncBookmarkButtons() {
    enhanceAlphabetTable('vowelRows', 'vowels', 'vowel');
    enhanceAlphabetTable('consonantRows', 'consonants', 'consonant');
    enhanceSentenceTable();
    enhanceGrammarCards();
    enhanceFlashcardArea();
    var stars = document.querySelectorAll('[data-v3c-star="true"]');
    for (var i = 0; i < stars.length; i++) {
      if (typeof stars[i].__v3cSync === 'function') {
        try { stars[i].__v3cSync(); } catch (_) {}
      }
    }
  }

  function scheduleBookmarkSync() {
    if (syncScheduled) return;
    syncScheduled = true;
    var run = function () { syncScheduled = false; syncBookmarkButtons(); };
    if (typeof window.requestAnimationFrame === 'function') window.requestAnimationFrame(run);
    else window.setTimeout(run, 16);
  }

  function installBookmarkHooks() {
    installBackupBridge();
    syncBookmarkButtons();
    if (observersInstalled) return;
    observersInstalled = true;

    if (typeof window.MutationObserver === 'function') {
      ['vowelRows', 'consonantRows', 'sentenceRows', 'tipGroups', 'flashLetter'].forEach(function (id) {
        var node = document.getElementById(id);
        if (!node) return;
        try {
          var mo = new window.MutationObserver(scheduleBookmarkSync);
          mo.observe(node, { childList: true, characterData: true, subtree: true });
        } catch (_) {}
      });
    }
    if (V2.bridge && typeof V2.bridge.onStateChange === 'function') {
      try { V2.bridge.onStateChange(scheduleBookmarkSync); } catch (_) {}
    }
    ['learningSelect', 'languageSelect'].forEach(function (id) {
      var sel = document.getElementById(id);
      if (sel) sel.addEventListener('change', scheduleBookmarkSync);
    });
  }

  C.version = '3.0.0-optionC-part1';
  C.store = store;
  C.bookmarks = bookmarks;
  C.tracing = tracing;
  C.hooks = { installBookmarkHooks: installBookmarkHooks, syncBookmarkButtons: syncBookmarkButtons };

  installBackupBridge();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', installBookmarkHooks, { once: true });
  } else {
    installBookmarkHooks();
  }
})(window, document);
</script>"""

V3C_BOOTSTRAP_SCRIPT = r"""<script id="v3c-bootstrap">
/* === OPTION C — INTEGRATION BOOTSTRAP (8-Tab Study Studio + Global Search Wiring) === */
(function (window, document) {
  'use strict';

  var V2 = (window.VarnamalaV2 = window.VarnamalaV2 || {});
  var B = (V2.B = V2.B || {});
  var C = (V2.C = V2.C || {});
  if (C.__bootstrapLoaded) return;
  C.__bootstrapLoaded = true;

  var OPT_C_TABS = { tracing: true, wordbook: true, audio: true };
  var OPT_B_TABS = { revision: true, vocab: true, listening: true, sentences: true, dashboard: true };

  var COPY = {
    en: {
      tabTracing: 'Tracing',
      tabWordbook: 'Wordbook',
      tabAudio: 'Audio Studio',
      searchLabel: 'Search everything (Ctrl+K)',
      studioDesc: 'Spaced revision, vocabulary, listening, sentence building, dashboard, handwriting tracing, personal wordbook, and audio shadowing — all offline.',
      unavailable: 'This studio module could not be loaded.'
    },
    hi: {
      tabTracing: 'लेखन अभ्यास',
      tabWordbook: 'शब्द-पुस्तिका',
      tabAudio: 'ऑडियो स्टूडियो',
      searchLabel: 'सब कुछ खोजें (Ctrl+K)',
      studioDesc: 'स्पेस्ड रिवीज़न, शब्दावली, श्रवण, वाक्य निर्माण, डैशबोर्ड, हस्तलेखन अभ्यास, शब्द-पुस्तिका और ऑडियो शैडोइंग — पूरी तरह ऑफ़लाइन।',
      unavailable: 'यह स्टूडियो मॉड्यूल लोड नहीं हो सका।'
    },
    bn: {
      tabTracing: 'হাতের লেখা',
      tabWordbook: 'শব্দভাণ্ডার বই',
      tabAudio: 'অডিও স্টুডিও',
      searchLabel: 'সব কিছু খুঁজুন (Ctrl+K)',
      studioDesc: 'স্পেসড রিভিশন, শব্দভাণ্ডার, শোনা, বাক্য গঠন, ড্যাশবোর্ড, হাতের লেখা অনুশীলন, ব্যক্তিগত ওয়ার্ডবুক ও অডিও শ্যাডোয়িং — সম্পূর্ণ অফলাইনে।',
      unavailable: 'এই স্টুডিও মডিউলটি লোড করা যায়নি।'
    }
  };

  var mountedC = {};
  var tracingInstance = null;

  function getUiLang() {
    try {
      if (V2.bridge && typeof V2.bridge.getUiLang === 'function') {
        var l = V2.bridge.getUiLang();
        if (COPY[l]) return l;
      }
    } catch (_) {}
    var sel = document.getElementById('languageSelect');
    return (sel && COPY[sel.value]) ? sel.value : 'en';
  }

  function getDirection() {
    try {
      if (V2.bridge && typeof V2.bridge.getDirection === 'function') {
        return V2.bridge.getDirection() === 'hi-bn' ? 'hi-bn' : 'bn-hi';
      }
    } catch (_) {}
    var sel = document.getElementById('learningSelect');
    return (sel && sel.value === 'bn') ? 'hi-bn' : 'bn-hi';
  }

  function localizeOptionCChrome() {
    var c = COPY[getUiLang()] || COPY.en;
    var labels = document.querySelectorAll('#v2b-studio-section [data-v3c-i18n]');
    for (var i = 0; i < labels.length; i++) {
      var k = labels[i].getAttribute('data-v3c-i18n');
      if (c[k]) labels[i].textContent = c[k];
    }
    var desc = document.getElementById('v2b-studio-desc');
    if (desc) desc.textContent = c.studioDesc;

    var searchBtn = document.getElementById('v3c-global-search-btn');
    if (searchBtn) {
      searchBtn.setAttribute('aria-label', c.searchLabel);
      searchBtn.title = c.searchLabel;
    }
  }

  function updateWordbookBadge() {
    var badge = document.getElementById('v3c-wordbook-badge');
    if (!badge || !C.bookmarks || typeof C.bookmarks.list !== 'function') return;
    try {
      var count = C.bookmarks.list(getDirection()).length;
      badge.textContent = String(count);
      badge.hidden = count <= 0;
    } catch (_) {}
  }

  function renderUnavailable(panelEl) {
    if (!panelEl) return;
    var c = COPY[getUiLang()] || COPY.en;
    panelEl.innerHTML = '<div class="v2b-empty-card"><p>' + c.unavailable + '</p></div>';
  }

  function ensureCTabMounted(tabId) {
    if (mountedC[tabId]) return;
    var panel = document.getElementById('v2b-panel-' + tabId);
    if (!panel) return;
    mountedC[tabId] = true;
    try {
      if (tabId === 'tracing') {
        if (C.TracingUI && typeof C.TracingUI.mount === 'function') tracingInstance = C.TracingUI.mount(panel);
        else renderUnavailable(panel);
      } else if (tabId === 'wordbook') {
        if (C.WordbookUI && typeof C.WordbookUI.mount === 'function') C.WordbookUI.mount(panel);
        else renderUnavailable(panel);
      } else if (tabId === 'audio') {
        if (C.AudioStudioUI && typeof C.AudioStudioUI.mount === 'function') C.AudioStudioUI.mount(panel);
        else renderUnavailable(panel);
      }
    } catch (err) {
      mountedC[tabId] = false;
      if (window.console && console.error) console.error('[v3c-bootstrap] Mount failed for', tabId, err);
      renderUnavailable(panel);
    }
  }

  function refreshCTab(tabId) {
    try {
      if (tabId === 'tracing' && tracingInstance && typeof tracingInstance.refresh === 'function') tracingInstance.refresh();
      else if (tabId === 'wordbook' && C.WordbookUI && typeof C.WordbookUI.refresh === 'function') C.WordbookUI.refresh();
      else if (tabId === 'audio' && C.AudioStudioUI && typeof C.AudioStudioUI.refresh === 'function') C.AudioStudioUI.refresh();
    } catch (_) {}
  }

  function deactivateCTabs() {
    var cBtns = document.querySelectorAll('#v2b-studio-section [data-v3c-tab]');
    for (var i = 0; i < cBtns.length; i++) {
      var id = cBtns[i].getAttribute('data-v3c-tab');
      cBtns[i].classList.remove('v2b-is-active');
      cBtns[i].setAttribute('aria-selected', 'false');
      var panel = document.getElementById('v2b-panel-' + id);
      if (panel) panel.hidden = true;
    }
  }

  function deactivateBTabs() {
    var bBtns = document.querySelectorAll('#v2b-studio-section [data-v2b-tab]');
    for (var i = 0; i < bBtns.length; i++) {
      var id = bBtns[i].getAttribute('data-v2b-tab');
      bBtns[i].classList.remove('v2b-is-active');
      bBtns[i].setAttribute('aria-selected', 'false');
      var panel = document.getElementById('v2b-panel-' + id);
      if (panel) panel.hidden = true;
    }
  }

  function activateCTab(tabId, shouldScroll) {
    if (!OPT_C_TABS[tabId]) return;
    deactivateBTabs();
    var cBtns = document.querySelectorAll('#v2b-studio-section [data-v3c-tab]');
    for (var i = 0; i < cBtns.length; i++) {
      var id = cBtns[i].getAttribute('data-v3c-tab');
      var sel = id === tabId;
      cBtns[i].classList.toggle('v2b-is-active', sel);
      cBtns[i].setAttribute('aria-selected', sel ? 'true' : 'false');
      var panel = document.getElementById('v2b-panel-' + id);
      if (panel) panel.hidden = !sel;
    }
    ensureCTabMounted(tabId);
    refreshCTab(tabId);
    if (shouldScroll) {
      var section = document.getElementById('v2b-studio-section');
      if (section && typeof section.scrollIntoView === 'function') {
        var reduced = V2.ui && typeof V2.ui.prefersReducedMotion === 'function' && V2.ui.prefersReducedMotion();
        section.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
      }
    }
  }

  function refreshAllOptionC() {
    localizeOptionCChrome();
    updateWordbookBadge();
    if (C.hooks && typeof C.hooks.syncBookmarkButtons === 'function') {
      try { C.hooks.syncBookmarkButtons(); } catch (_) {}
    }
    Object.keys(mountedC).forEach(function (id) {
      if (mountedC[id]) refreshCTab(id);
    });
  }

  function init() {
    var origNavigateTo = typeof B.navigateTo === 'function' ? B.navigateTo : null;
    B.navigateTo = function (tabId, filterObj) {
      if (OPT_C_TABS[tabId]) { activateCTab(tabId, true); return; }
      if (OPT_B_TABS[tabId]) deactivateCTabs();
      if (origNavigateTo) return origNavigateTo.call(B, tabId, filterObj);
    };

    var cBtns = document.querySelectorAll('#v2b-studio-section [data-v3c-tab]');
    for (var i = 0; i < cBtns.length; i++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          activateCTab(btn.getAttribute('data-v3c-tab'), false);
        });
      })(cBtns[i]);
    }

    var bBtns = document.querySelectorAll('#v2b-studio-section [data-v2b-tab]');
    for (var j = 0; j < bBtns.length; j++) {
      bBtns[j].addEventListener('click', deactivateCTabs);
    }

    var searchBtn = document.getElementById('v3c-global-search-btn');
    if (searchBtn) {
      searchBtn.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        if (C.SearchModal && typeof C.SearchModal.open === 'function') C.SearchModal.open();
      });
    }

    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && String(e.key || '').toLowerCase() === 'k') {
        e.preventDefault();
        if (C.SearchModal && typeof C.SearchModal.open === 'function') C.SearchModal.open();
      }
    });

    localizeOptionCChrome();
    updateWordbookBadge();

    if (V2.bridge && typeof V2.bridge.onStateChange === 'function') {
      V2.bridge.onStateChange(function () { window.requestAnimationFrame(refreshAllOptionC); });
    }
    ['learningSelect', 'languageSelect', 'textSizeSelect'].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener('change', function () { window.requestAnimationFrame(refreshAllOptionC); });
    });
    if (C.store && typeof C.store.onChange === 'function') {
      C.store.onChange(function () {
        updateWordbookBadge();
        if (mountedC.wordbook && C.WordbookUI && typeof C.WordbookUI.refresh === 'function') C.WordbookUI.refresh();
        if (mountedC.tracing && tracingInstance && typeof tracingInstance.refresh === 'function') tracingInstance.refresh();
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})(window, document);
</script>"""


def require_replace(text: str, old: str, new: str, label: str, count: int = 1) -> str:
    if old not in text:
        raise RuntimeError(f"Patch anchor not found for: {label}")
    return text.replace(old, new, count)


def extract_tag_block(html: str, tag: str, elem_id: str) -> str:
    pattern = rf'<{tag}\b[^>]*\bid=["\']{re.escape(elem_id)}["\'][^>]*>[\s\S]*?</{tag}>'
    m = re.search(pattern, html)
    if not m:
        raise RuntimeError(f"Could not find <{tag} id=\"{elem_id}\">")
    return m.group(0)


def patch_c1_styles(style_block: str) -> str:
    # 1. Prevent .v3c-badge HTML flex/border rules from colliding with C3a SVG <g class="v3c-badge">
    style_block = style_block.replace(".v3c-badge {", ".v3c-badge:not(g) {")
    # 2. Scope C1 search-modal rules so they do not override C2's flex .v3c-search-dialog controls
    for cls in [
        ".v3c-search-input-wrap {",
        ".v3c-search-input {",
        ".v3c-search-input:focus {",
        ".v3c-search-clear {",
        ".v3c-search-results {",
    ]:
        style_block = style_block.replace(cls, ".v3c-search-modal " + cls)
    # 3. Ensure all Option C interactive surfaces are hidden cleanly in @media print
    style_block = require_replace(
        style_block,
        "  .v3c-wb-shell {\n    display: none !important;\n  }",
        "  .v3c-wb-shell,\n  .v3c-search-overlay,\n  .v3c-tracing,\n  .v3c-audio-studio,\n  .v3c-wordbook-root {\n    display: none !important;\n  }",
        "C1 @media print",
    )
    return style_block


def patch_c2(script_block: str) -> str:
    # 1. Scope .v3c-pill and .v3c-empty inside C2 + harmonize forest-green accent & 88dvh
    script_block = require_replace(
        script_block,
        "        max-height: 88vh;\n",
        "        max-height: 88vh;\n        max-height: 88dvh;\n",
        "C2 88dvh",
    )
    script_block = require_replace(
        script_block,
        "      .v3c-pill {",
        "      .v3c-search-overlay .v3c-pill,\n      .v3c-wordbook-root .v3c-pill {",
        "C2 scope .v3c-pill",
    )
    script_block = require_replace(
        script_block,
        '      .v3c-pill[aria-pressed="true"] {\n        border-color: #526fbb;\n        background: #edf2ff;\n        color: #294a9a;',
        '      .v3c-search-overlay .v3c-pill[aria-pressed="true"],\n      .v3c-wordbook-root .v3c-pill[aria-pressed="true"] {\n        border-color: var(--v2-accent, #103f37);\n        background: var(--v2-green-bg, #e7f4ea);\n        color: var(--v2-green-ink, #144424);',
        "C2 harmonize pill theme",
    )
    script_block = script_block.replace("#526fbb", "var(--v2-accent, #103f37)").replace(
        "#405caa", "var(--v2-accent-hover, #0a2e28)"
    )

    # 2. Fix BOOKMARKS & SRS calls to pass canonical direction + option objects
    script_block = require_replace(
        script_block,
        "var list = safeCall(BOOKMARKS.list, BOOKMARKS, [], []);",
        "var bm = C.bookmarks || BOOKMARKS; var list = safeCall(bm.list, bm, [getDirection()], []);",
        "C2 BOOKMARKS.list(dir)",
    )
    script_block = require_replace(
        script_block,
        "return !!safeCall(BOOKMARKS.has, BOOKMARKS, [id], false);",
        "var bm = C.bookmarks || BOOKMARKS; return !!safeCall(bm.has, bm, [getDirection(), id], false);",
        "C2 BOOKMARKS.has(dir, id)",
    )
    script_block = require_replace(
        script_block,
        """      if (hasBookmark(id)) {
        safeCall(BOOKMARKS.remove, BOOKMARKS, [id]);
      } else {
        /*
          The record object includes its stable ID and source content.
          This lets the bookmark store retain enough data for custom
          or dynamically indexed items as well as built-in content.
        */
        safeCall(BOOKMARKS.toggle, BOOKMARKS, [{
          id: id,
          itemId: id,
          type: record.type,
          category: record.category,
          title: record.title,
          hi: record.hi,
          bn: record.bn,
          roman: record.roman,
          english: record.english,
          note: record.note || "",
          tags: record.tags || [],
          item: record.raw || null
        }]);
      }""",
        """      var bm = C.bookmarks || BOOKMARKS;
      var dir = getDirection();
      if (hasBookmark(id)) {
        safeCall(bm.remove, bm, [dir, id]);
      } else {
        var tgt = getTargetLanguage();
        safeCall(bm.toggle, bm, [dir, {
          id: id,
          type: record.type || record.category,
          title: record.title,
          subtitle: record.english || record.snippet || "",
          hi: record.hi,
          bn: record.bn,
          pron: record.roman,
          audioText: tgt === "bn" ? (record.bn || record.primary) : (record.hi || record.primary),
          audioLang: tgt,
          note: record.note || "",
          tags: record.tags || [],
          sourceRef: record.chapterId ? { chapterId: Number(record.chapterId) } : (record.anchor ? { sectionId: record.anchor } : undefined)
        }]);
      }""",
        "C2 bookmarkResult",
    )

    # 3. Strip injected ☆/★ from scraped table cells in getTextFromNode
    script_block = require_replace(
        script_block,
        """  function getTextFromNode(node) {
    if (!node) return "";

    return clean(
      node.getAttribute("data-text") ||
      node.getAttribute("aria-label") ||
      node.textContent ||
      ""
    );
  }""",
        """  function getTextFromNode(node) {
    if (!node) return "";
    var innerNote = node.querySelector && node.querySelector(".v3c-note-cell-text");
    if (innerNote) return clean(innerNote.textContent || "");
    return clean(
      (node.getAttribute("data-text") ||
      node.getAttribute("aria-label") ||
      node.textContent ||
      "").replace(/[☆★]/g, "")
    );
  }""",
        "C2 getTextFromNode strip stars",
    )

    # 4. Fix numeric chapterId for ChaptersUI.openChapter (both SearchModal & WordbookUI)
    script_block = script_block.replace(
        "[record.chapterId]",
        "[Number(record.chapterId)]",
    )

    # 5. Remove overly broad delegated click selector inside SearchModal.build + localize SearchModal on open
    script_block = require_replace(
        script_block,
        """      /* Header search trigger: supports common host button conventions. */
      DOC.addEventListener("click", function (event) {
        var target = event.target;
        if (!target || !target.closest) return;

        var trigger = target.closest(
          "[data-open-search], [data-action='search'], " +
          "#searchButton, #globalSearchButton, .search-trigger, " +
          "button[aria-label*='search' i], button[title*='search' i]"
        );

        if (!trigger) return;
        event.preventDefault();
        openModal();
      });""",
        """      /* Header search button (#v3c-global-search-btn) is wired cleanly by #v3c-bootstrap. */""",
        "C2 remove broad search click hijack",
    )
    script_block = require_replace(
        script_block,
        "      renderPills();\n      renderResults();\n\n      var isTouch = false;",
        """      var h2 = overlay && overlay.querySelector("#v3c-search-title");
      var subP = overlay && overlay.querySelector(".v3c-search-heading p");
      if (h2) h2.textContent = t("title");
      if (subP) subP.textContent = t("subtitle");
      if (input) { input.placeholder = t("input"); input.setAttribute("aria-label", t("input")); }
      renderPills();
      renderResults();

      var isTouch = false;""",
        "C2 SearchModal dynamic i18n",
    )

    # 6. Fix duplicate `weak:` keys in WordbookUI.LABELS (EN / HI / BN)
    script_block = require_replace(
        script_block,
        '        cancel: "End review",\n        weak: "Weak",',
        '        cancel: "End review",\n        weakBadge: "Weak",',
        "C2 LABELS.en weakBadge",
    )
    script_block = require_replace(
        script_block,
        '        cancel: "अभ्यास समाप्त करें",\n        weak: "कमज़ोर",',
        '        cancel: "अभ्यास समाप्त करें",\n        weakBadge: "कमज़ोर",',
        "C2 LABELS.hi weakBadge",
    )
    script_block = require_replace(
        script_block,
        '        cancel: "অনুশীলন বন্ধ করুন",\n        weak: "দুর্বল",',
        '        cancel: "অনুশীলন বন্ধ করুন",\n        weakBadge: "দুর্বল",',
        "C2 LABELS.bn weakBadge",
    )
    script_block = require_replace(
        script_block,
        'var weakBadge = makeElement("span", "v3c-category-badge", t("weak"));',
        'var weakBadge = makeElement("span", "v3c-category-badge", t("weakBadge"));',
        "C2 card weakBadge usage",
    )

    # 7. Put #v2b-panel-wordbook first in WordbookUI.resolveHost
    script_block = require_replace(
        script_block,
        '      var candidates = [\n        \'[data-tab-panel="wordbook"]\',',
        '      var candidates = [\n        \'#v2b-panel-wordbook\',\n        \'[data-tab-panel="wordbook"]\',',
        "C2 WordbookUI resolveHost",
    )

    # 8. Fix WordbookUI SRS calls (getWeakItems, registerItem, recordOutcome)
    script_block = require_replace(
        script_block,
        "var weak = safeCall(SRS.getWeakItems, SRS, [], []);",
        "var srsApi = (V.B && V.B.srs) || SRS; var weak = safeCall(srsApi.getWeakItems, srsApi, [getDirection(), 200], []);",
        "C2 SRS.getWeakItems(dir)",
    )
    script_block = require_replace(
        script_block,
        """    function makeSrsPayload(record) {
      var target = getTargetLanguage();

      return {
        id: record.bookmarkId || record.id,
        type: record.type || record.category || "Vocabulary",
        category: record.category || record.type || "Vocabulary",
        source: "wordbook",
        direction: getDirection(),
        title: record.title,
        prompt: target === "bn"
          ? (record.hi || record.english || record.title)
          : (record.bn || record.english || record.title),
        answer: target === "bn"
          ? (record.bn || record.primary || record.title)
          : (record.hi || record.primary || record.title),
        hi: record.hi,
        bn: record.bn,
        roman: record.roman,
        english: record.english,
        note: record.note || ""
      };
    }

    function registerForRevision(record) {
      if (typeof SRS.registerItem !== "function") {
        showToast("SRS revision service is unavailable.");
        return false;
      }

      var payload = makeSrsPayload(record);
      var result = safeCall(SRS.registerItem, SRS, [payload], null);""",
        """    function makeSrsPayload(record) {
      var target = getTargetLanguage();
      var rawType = String(record.type || record.category || "vocab").toLowerCase();
      var srsType = /letter|vowel|consonant/.test(rawType) ? "letter" : (/sentence/.test(rawType) ? "sentence" : "vocab");
      var frontText = target === "bn"
        ? (record.hi || record.english || record.title)
        : (record.bn || record.english || record.title);
      var backText = target === "bn"
        ? (record.bn || record.primary || record.title)
        : (record.hi || record.primary || record.title);

      return {
        id: record.bookmarkId || record.id,
        type: srsType,
        topic: "wordbook",
        front: frontText,
        back: backText,
        pron: record.roman || "",
        audioText: backText,
        audioLang: target,
        note: record.note || record.english || ""
      };
    }

    function registerForRevision(record) {
      var srsApi = (V.B && V.B.srs) || SRS;
      if (typeof srsApi.registerItem !== "function") {
        showToast("SRS revision service is unavailable.");
        return false;
      }

      var payload = makeSrsPayload(record);
      var result = safeCall(srsApi.registerItem, srsApi, [getDirection(), payload], null);""",
        "C2 SRS.registerItem(dir, payload)",
    )
    script_block = require_replace(
        script_block,
        """      safeCall(SRS.recordOutcome, SRS, [
        record.bookmarkId || record.id,
        correct,
        {
          source: "wordbook-flash-drill",
          direction: getDirection()
        }
      ]);""",
        """      var srsApi = (V.B && V.B.srs) || SRS;
      var p = makeSrsPayload(record);
      safeCall(srsApi.recordOutcome, srsApi, [{
        dir: getDirection(),
        id: p.id,
        type: p.type,
        topic: "wordbook",
        front: p.front,
        back: p.back,
        pron: p.pron,
        audioText: p.audioText,
        audioLang: p.audioLang,
        note: p.note,
        isCorrect: Boolean(correct),
        quality: correct ? 4 : 1
      }]);""",
        "C2 SRS.recordOutcome(opts)",
    )

    # 9. Fix WordbookUI bookmark mutations (setTags, remove, setNote)
    script_block = require_replace(
        script_block,
        """      safeCall(
        BOOKMARKS.setTags,
        BOOKMARKS,
        [record.bookmarkId || record.id, current]
      );""",
        """      var bm = C.bookmarks || BOOKMARKS;
      safeCall(bm.setTags, bm, [getDirection(), record.bookmarkId || record.id, current]);""",
        "C2 BOOKMARKS.setTags(dir, id, tags)",
    )
    script_block = require_replace(
        script_block,
        "        safeCall(BOOKMARKS.remove, BOOKMARKS, [removeId]);",
        "        var bm = C.bookmarks || BOOKMARKS;\n        safeCall(bm.remove, bm, [getDirection(), removeId]);",
        "C2 BOOKMARKS.remove(dir, id)",
    )
    script_block = require_replace(
        script_block,
        "        safeCall(BOOKMARKS.setNote, BOOKMARKS, [id, note]);",
        "        var bm = C.bookmarks || BOOKMARKS;\n        safeCall(bm.setNote, bm, [getDirection(), id, note]);",
        "C2 BOOKMARKS.setNote(dir, id, note)",
    )

    # 10. Re-localize WordbookUI shell on refresh + disable eager autoMountWordbook (handled lazily by #v3c-bootstrap)
    script_block = require_replace(
        script_block,
        "      renderFilters();\n      renderCards();\n      if (state.drillActive) renderDrill();",
        """      var tEl = rootNode.querySelector(".v3c-wb-title");
      var subEl = rootNode.querySelector(".v3c-wb-header p");
      var lbls = rootNode.querySelectorAll(".v3c-wb-filter-label");
      var weakSp = rootNode.querySelector("[data-v3c-weak] + span");
      var noteSp = rootNode.querySelector("[data-v3c-notes] + span");
      var kwIn = rootNode.querySelector("[data-v3c-keyword]");
      var sAll = rootNode.querySelector("[data-v3c-send-all]");
      var qRev = rootNode.querySelector("[data-v3c-quick-review]");
      if (tEl) tEl.textContent = t("title");
      if (subEl) subEl.textContent = t("subtitle");
      if (lbls[0]) lbls[0].textContent = t("filterByType");
      if (lbls[1]) lbls[1].textContent = t("filterByTags");
      if (lbls[2]) lbls[2].textContent = t("smart");
      if (weakSp) weakSp.textContent = t("weak");
      if (noteSp) noteSp.textContent = t("notes");
      if (kwIn) { kwIn.placeholder = t("search"); kwIn.setAttribute("aria-label", t("search")); }
      if (sAll) sAll.textContent = t("sendAll");
      if (qRev) qRev.textContent = t("quickReview");
      renderFilters();
      renderCards();
      if (state.drillActive) renderDrill();""",
        "C2 WordbookUI refresh re-localize",
    )
    script_block = require_replace(
        script_block,
        """  if (DOC.readyState === "loading") {
    DOC.addEventListener("DOMContentLoaded", autoMountWordbook);
  } else {
    autoMountWordbook();
  }""",
        """  /* Lazy-mounted into #v2b-panel-wordbook by #v3c-bootstrap. */""",
        "C2 defer autoMountWordbook",
    )
    return script_block


def patch_c3a(script_block: str) -> str:
    # 1. Fix INVERTED getDirectionScript(): bn-hi = learning Hindi ('hi'), hi-bn = learning Bangla ('bn')
    if "3.2.0-c3a-canvas" in script_block:
        return script_block
    script_block = require_replace(
        script_block,
        """  function getDirectionScript() {
    var bridge = getBridge();
    var raw = safeCall(bridge.getDirection, 'hi-bn', bridge);
    raw = String(raw || 'hi-bn').toLowerCase().replace(/\\s/g, '');

    /*
     * The first script in a direction is treated as the source script.
     * Examples:
     *   hi-bn, hi_to_bn, hindi-bangla -> hi
     *   bn-hi, bn_to_hi, bangla-hindi -> bn
     */
    if (
      raw.indexOf('bn-hi') === 0 ||
      raw.indexOf('bn_to_hi') === 0 ||
      raw.indexOf('bangla-hindi') === 0 ||
      raw.indexOf('bn2hi') === 0
    ) {
      return 'bn';
    }

    if (
      raw.indexOf('bn') === 0 ||
      raw.indexOf('bangla') === 0
    ) {
      return 'bn';
    }

    return 'hi';
  }""",
        """  function getDirectionScript() {
    var bridge = getBridge();
    var raw = safeCall(bridge.getDirection, 'bn-hi', bridge);
    raw = String(raw || 'bn-hi').toLowerCase().replace(/\\s/g, '');
    /* bn-hi = Bangla speaker learning Hindi ('hi'); hi-bn = Hindi speaker learning Bangla ('bn') */
    if (raw.indexOf('hi-bn') === 0 || raw.indexOf('hi_to_bn') === 0 || raw.indexOf('hindi-bangla') === 0 || raw.indexOf('hi2bn') === 0) {
      return 'bn';
    }
    return 'hi';
  }

  function dirForScript(sc) {
    return sc === 'bn' ? 'hi-bn' : 'bn-hi';
  }""",
        "C3a getDirectionScript fix",
    )

    # 2. Harmonize palette + Android vertical scroll gutter around SVG
    script_block = script_block.replace("--v3c-accent: #315fcb;", "--v3c-accent: var(--v2-accent, #103f37);")
    script_block = script_block.replace("--v3c-accent-soft: #eaf0ff;", "--v3c-accent-soft: var(--v2-green-bg, #e7f4ea);")
    script_block = require_replace(
        script_block,
        "      .v3c-canvas-wrap {\n        position: relative;\n        width: 100%;",
        "      .v3c-canvas-wrap {\n        position: relative;\n        width: min(340px, 100%);\n        margin: 0 auto;",
        "C3a canvas scroll gutter",
    )

    # 3. Add Bangla title / Hindi counterpart / readyToCheck strings in COPY
    script_block = require_replace(
        script_block,
        "      title: 'Devanagari Tracing Studio',",
        "      title: 'Devanagari Tracing Studio',\n      titleBn: 'Bangla Tracing Studio',\n      peerHi: 'Hindi counterpart',\n      readyToCheck: 'Stroke drawn. Tap \"Check stroke\" to score or \"Clear stroke\" to retry.',",
        "C3a COPY.en additions",
    )
    script_block = require_replace(
        script_block,
        "      title: 'देवनागरी लेखन अभ्यास',",
        "      title: 'देवनागरी लेखन अभ्यास',\n      titleBn: 'बांग्ला लेखन अभ्यास',\n      peerHi: 'हिन्दी समकक्ष',\n      readyToCheck: 'रेखा बन गई। जाँचने के लिए \"रेखा जाँचें\" दबाएँ या मिटाकर फिर बनाएं।',",
        "C3a COPY.hi additions",
    )
    script_block = require_replace(
        script_block,
        "      title: 'দেবনাগরী লেখার অনুশীলন',",
        "      title: 'দেবনাগরী লেখার অনুশীলন',\n      titleBn: 'বাংলা লেখার অনুশীলন',\n      peerHi: 'হিন্দি সমতুল্য',\n      readyToCheck: 'দাগ আঁকা হয়েছে। যাচাই করতে \"দাগ যাচাই করুন\" চাপুন বা মুছে আবার আঁকুন।',",
        "C3a COPY.bn additions",
    )

    # 4. Fix C.tracing & C.bookmarks canonical direction + object calls
    script_block = require_replace(
        script_block,
        "    return !!safeCall(tracing.isMastered, false, tracing, [script, char]);",
        "    return !!safeCall(tracing.isMastered, false, tracing, [dirForScript(script), char]);",
        "C3a safeIsMastered dir",
    )
    script_block = require_replace(
        script_block,
        "    return !!safeCall(bookmarks.has, false, bookmarks, [script, char]);",
        "    return !!safeCall(bookmarks.has, false, bookmarks, [dirForScript(script), 'trace:' + script + ':' + char]);",
        "C3a safeIsBookmarked dir+id",
    )
    script_block = require_replace(
        script_block,
        "    return safeCall(tracing.getStats, null, tracing, [script]);",
        "    return safeCall(tracing.getStats, null, tracing, [dirForScript(script)]);",
        "C3a getStatsFor dir",
    )
    script_block = require_replace(
        script_block,
        "    host.setAttribute('data-v3c-version', 'c3a');",
        "    host.setAttribute('data-v3c-version', 'c3a');\n    host.setAttribute('data-no-speech', 'true');",
        "C3a data-no-speech",
    )

    # 5. Add visible Bookmark button inside buttonRow + fix toggleBookmark & markPractised
    script_block = require_replace(
        script_block,
        """    var clearButton = makeButton('', '');
    var checkButton = makeButton('v3c-button-primary', '');
    var masterButton = makeButton('v3c-button-success v3c-button-wide', '');

    buttonRow.appendChild(listenButton);
    buttonRow.appendChild(guideButton);
    buttonRow.appendChild(clearButton);
    buttonRow.appendChild(checkButton);
    buttonRow.appendChild(masterButton);""",
        """    var clearButton = makeButton('', '');
    var checkButton = makeButton('v3c-button-primary', '');
    var bookmarkButton = makeButton('', '');
    var masterButton = makeButton('v3c-button-success v3c-button-wide', '');

    buttonRow.appendChild(listenButton);
    buttonRow.appendChild(guideButton);
    buttonRow.appendChild(clearButton);
    buttonRow.appendChild(checkButton);
    buttonRow.appendChild(bookmarkButton);
    buttonRow.appendChild(masterButton);""",
        "C3a visible bookmark button",
    )
    script_block = require_replace(
        script_block,
        "      if (drawingPoints.length >= 2) {\n        setFeedback(getText().drawFirst, '');\n      }",
        "      if (drawingPoints.length >= 2) {\n        setFeedback(getText().readyToCheck || getText().startHint, '');\n      }",
        "C3a handlePointerUp feedback fix",
    )
    script_block = require_replace(
        script_block,
        "        [script, currentEntry.char, !!mastered]",
        "        [dirForScript(script), currentEntry.char, !!mastered]",
        "C3a markPractised dir",
    )
    script_block = require_replace(
        script_block,
        "          completed = true;\n          markPractised(false);",
        "          completed = true;\n          markPractised(currentIsMastered());",
        "C3a preserve mastered flag on completion",
    )
    script_block = require_replace(
        script_block,
        """      if (typeof bookmarks.toggle === 'function') {
        safeCall(
          bookmarks.toggle,
          undefined,
          bookmarks,
          [script, currentEntry.char]
        );
        renderAll();
      }""",
        """      if (typeof bookmarks.toggle === 'function') {
        var dir = dirForScript(script);
        safeCall(bookmarks.toggle, undefined, bookmarks, [dir, {
          id: 'trace:' + script + ':' + currentEntry.char,
          type: 'letter',
          title: currentEntry.char + (currentEntry.peer ? '  ⇄  ' + currentEntry.peer : ''),
          subtitle: currentEntry.pron || '',
          hi: script === 'hi' ? currentEntry.char : (currentEntry.peer || ''),
          bn: script === 'bn' ? currentEntry.char : (currentEntry.peer || ''),
          pron: currentEntry.pron || '',
          audioText: currentEntry.char,
          audioLang: script,
          sourceRef: { tabId: 'tracing' }
        }]);
        renderAll();
      }""",
        "C3a toggleBookmark canonical object",
    )
    script_block = require_replace(
        script_block,
        "        [script, currentEntry.char, newValue]",
        "        [dirForScript(script), currentEntry.char, newValue]",
        "C3a toggleMastered dir",
    )
    script_block = require_replace(
        script_block,
        "      titleNode.textContent = t.title;",
        "      titleNode.textContent = (script === 'bn' && t.titleBn) ? t.titleBn : t.title;",
        "C3a dynamic title for Bangla",
    )
    script_block = require_replace(
        script_block,
        "      metaPeerLabel.textContent = t.peer;",
        "      metaPeerLabel.textContent = (script === 'bn' && t.peerHi) ? t.peerHi : t.peer;",
        "C3a dynamic peer label for Bangla",
    )
    script_block = require_replace(
        script_block,
        "      if (currentIsBookmarked()) {",
        "      bookmarkButton.disabled = !hasEntry;\n      bookmarkButton.textContent = currentIsBookmarked() ? ('★ ' + t.bookmarked) : ('☆ ' + t.bookmark);\n      bookmarkButton.classList.toggle('v3c-bookmark-active', currentIsBookmarked());\n      if (currentIsBookmarked()) {",
        "C3a sync bookmarkButton",
    )
    script_block = require_replace(
        script_block,
        "    on(masterButton, 'click', toggleMastered);",
        "    on(bookmarkButton, 'click', toggleBookmark);\n    on(masterButton, 'click', toggleMastered);",
        "C3a bind bookmarkButton click",
    )
    return script_block


def patch_c4(script_block: str, survival_pack: dict | None) -> str:
    # 1. Optionally embed survival_audio_pack.json into /* [EMBEDDED_SURVIVAL_MP3_CLIPS] */
    if survival_pack:
        entries = []
        for k, v in survival_pack.items():
            entries.append(f"{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}")
        clips_body = ",".join(entries)
        script_block = require_replace(
            script_block,
            "/* [EMBEDDED_SURVIVAL_MP3_CLIPS] */",
            clips_body,
            "C4 embed survival_audio_pack.json",
        )

    # 2. Scope all C4 CSS selectors under .v3c-audio-studio & harmonize accent to #103f37
    script_block = script_block.replace("var(--v2-primary,#315da8)", "var(--v2-accent,#103f37)")
    for raw_sel in [
        "'.v3c-pill{",
        "'.v3c-pill[aria-pressed=\"true\"]{",
        "'.v3c-badge{",
        "'.v3c-badge-amber{",
        "'.v3c-btn{",
        "'.v3c-btn-primary{",
        "'.v3c-btn:disabled{",
    ]:
        scoped = raw_sel.replace("'.", "'.v3c-audio-studio .", 1)
        script_block = script_block.replace(raw_sel, scoped)

    # 3. Fix C.bookmarks.has / C.bookmarks.toggle canonical (dir, obj) calls
    script_block = require_replace(
        script_block,
        "          C.bookmarks.has(entry.id)",
        "          C.bookmarks.has(getDirection(), entry.id)",
        "C4 bookmarks.has(dir, id)",
    )
    script_block = require_replace(
        script_block,
        """    if (action === 'bookmark') {
      var id = button.getAttribute('data-id');

      try {
        if (C.bookmarks && typeof C.bookmarks.toggle === 'function') {
          C.bookmarks.toggle(id);
        }
      } catch (_) {}

      render();
      return;
    }""",
        """    if (action === 'bookmark') {
      var id = button.getAttribute('data-id');
      var entry = findSurvivalById(id);
      try {
        if (entry && C.bookmarks && typeof C.bookmarks.toggle === 'function') {
          var mText = (entry.meaning && (entry.meaning[uiState.uiLang] || entry.meaning.en)) || '';
          C.bookmarks.toggle(getDirection(), {
            id: entry.id,
            type: 'vocab',
            title: entry.text,
            subtitle: mText + (entry.counterpart ? ' · ' + entry.counterpart : ''),
            hi: entry.lang === 'hi' ? entry.text : entry.counterpart,
            bn: entry.lang === 'bn' ? entry.text : entry.counterpart,
            pron: entry.pron,
            audioText: entry.text,
            audioLang: entry.lang,
            sourceRef: { tabId: 'audio' }
          });
        }
      } catch (_) {}

      render();
      return;
    }""",
        "C4 bookmarks.toggle(dir, obj)",
    )

    # 4. Record audio practice in C.store.recordAudioPractised
    script_block = require_replace(
        script_block,
        "    speakText(entry.text, entry.lang, !!slow);",
        "    speakText(entry.text, entry.lang, !!slow);\n    try { if (C.store && C.store.recordAudioPractised) C.store.recordAudioPractised(getDirection(), entry.id); } catch (_) {}",
        "C4 recordAudioPractised survival",
    )

    # 5. Fix tile comparison text on Hindi tiles (avoid duplicate "Hindi comparison: अ")
    script_block = require_replace(
        script_block,
        """          '<span class="v3c-tilecompare">' +
            escapeHTML(tr('hindiCompare')) + ': ' +
            escapeHTML(tile.hi) +
          '</span>' +""",
        """          (tile.hi && tile.hi !== tile.key
            ? ('<span class="v3c-tilecompare">' + escapeHTML(tile.hi) + '</span>')
            : '') +""",
        "C4 soundboard comparison label",
    )

    # 6. Prefer #v2b-panel-audio first in resolveMountTarget & defer eager auto-mount to #v3c-bootstrap
    script_block = require_replace(
        script_block,
        "    var selectors = [\n      '[data-v2b-tab-panel=\"audio\"]',",
        "    var selectors = [\n      '#v2b-panel-audio',\n      '[data-v2b-tab-panel=\"audio\"]',",
        "C4 resolveMountTarget #v2b-panel-audio",
    )
    script_block = require_replace(
        script_block,
        """  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      mount();
    }, { once: true });

  } else {
    mount();
  }""",
        """  /* Lazy-mounted into #v2b-panel-audio by #v3c-bootstrap. */""",
        "C4 defer eager auto-mount",
    )
    return script_block


def check_js_balance(js_code: str, label: str) -> None:
    """JS lexer checking (), {}, [] balance while skipping strings, template literals, comments, and regex literals."""
    stack = []
    pairs = {")": "(", "}": "{", "]": "["}
    i, n = 0, len(js_code)
    prev_tok = "start"
    regex_keywords = {
        "return", "case", "throw", "typeof", "void", "delete",
        "in", "instanceof", "new", "else", "do", "yield", "await", "of"
    }

    while i < n:
        ch = js_code[i]
        nxt = js_code[i + 1] if i + 1 < n else ""

        if ch in " \t\r\n":
            i += 1
            continue

        # Line comment
        if ch == "/" and nxt == "/":
            nl = js_code.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue

        # Block comment
        if ch == "/" and nxt == "*":
            end = js_code.find("*/", i + 2)
            if end == -1:
                raise RuntimeError(f"[{label}] Unterminated block comment")
            i = end + 2
            continue

        # Regex literal (when '/' cannot be division)
        if ch == "/" and prev_tok != "expr_end":
            i += 1
            in_class = False
            while i < n:
                rc = js_code[i]
                if rc == "\\":
                    i += 2
                    continue
                if rc == "[":
                    in_class = True
                elif rc == "]":
                    in_class = False
                elif rc == "/" and not in_class:
                    i += 1
                    while i < n and js_code[i].isalpha():
                        i += 1
                    break
                elif rc == "\n":
                    raise RuntimeError(f"[{label}] Unterminated regex literal at char {i}")
                i += 1
            prev_tok = "expr_end"
            continue

        # Single or double quoted string
        if ch in ("'", '"'):
            quote = ch
            i += 1
            while i < n:
                sc = js_code[i]
                if sc == "\\":
                    i += 2
                    continue
                if sc == quote:
                    i += 1
                    break
                i += 1
            else:
                raise RuntimeError(f"[{label}] Unterminated string literal ({quote})")
            prev_tok = "expr_end"
            continue

        # Template literal (handles ${...} interpolations)
        if ch == "`":
            i += 1
            while i < n:
                tc = js_code[i]
                if tc == "\\":
                    i += 2
                    continue
                if tc == "$" and i + 1 < n and js_code[i + 1] == "{":
                    i += 2
                    depth = 1
                    while i < n and depth > 0:
                        ec = js_code[i]
                        if ec in ("'", '"'):
                            q = ec
                            i += 1
                            while i < n:
                                if js_code[i] == "\\":
                                    i += 2
                                    continue
                                if js_code[i] == q:
                                    i += 1
                                    break
                                i += 1
                            continue
                        if ec == "{":
                            depth += 1
                        elif ec == "}":
                            depth -= 1
                        i += 1
                    continue
                if tc == "`":
                    i += 1
                    break
                i += 1
            else:
                raise RuntimeError(f"[{label}] Unterminated template literal (`)")
            prev_tok = "expr_end"
            continue

        if ch in "({[":
            stack.append(ch)
            prev_tok = "open"
            i += 1
            continue
        if ch in ")}]":
            if not stack or stack[-1] != pairs[ch]:
                raise RuntimeError(f"[{label}] Mismatched '{ch}' at char {i}")
            stack.pop()
            prev_tok = "expr_end" if ch in ")]" else "block_end"
            i += 1
            continue

        if ch.isalpha() or ch in "_$":
            start = i
            i += 1
            while i < n and (js_code[i].isalnum() or js_code[i] in "_$"):
                i += 1
            word = js_code[start:i]
            prev_tok = "op" if word in regex_keywords else "expr_end"
            continue

        if ch.isdigit():
            i += 1
            while i < n and (js_code[i].isalnum() or js_code[i] == "."):
                i += 1
            prev_tok = "expr_end"
            continue

        prev_tok = "op"
        i += 1

    if stack:
        raise RuntimeError(f"[{label}] Unclosed delimiters at EOF: {stack[-5:]}")


def get_embedded_audio_sha256(html: str) -> str:
    m = re.search(r"const embeddedAlphabetAudio = (\{[\s\S]*?\});", html)
    if not m:
        raise RuntimeError("embeddedAlphabetAudio object not found!")
    return hashlib.sha256(m.group(1).encode("utf-8")).hexdigest()


def verify_output(html: str, expected_audio_sha: str) -> None:
    # 1. Embedded alphabet audio integrity
    actual_sha = get_embedded_audio_sha256(html)
    if actual_sha != expected_audio_sha:
        raise RuntimeError(f"embeddedAlphabetAudio SHA-256 MISMATCH! {actual_sha} != {expected_audio_sha}")
    print(f"[PASS] embeddedAlphabetAudio SHA-256 unchanged: {actual_sha}")

    # 2. Strict load order before </head>
    head_end = html.rfind("</head>")
    head_part = html[:head_end]
    p_v2 = head_part.find('id="v2-core-styles"')
    p_v2b = head_part.find('id="v2b-styles"')
    p_v3c = head_part.find('id="v3c-styles"')
    assert 0 < p_v2 < p_v2b < p_v3c, f"Head style load order invalid: {p_v2}, {p_v2b}, {p_v3c}"
    print("[PASS] Strict <head> style order: #v2-core-styles -> #v2b-styles -> #v3c-styles")

    # 3. Strict load order before </body>
    body_end = html.rfind("</body>")
    order_ids = [
        "v2b-bootstrap",
        "v3c-core",
        "v3c-wordbook-search",
        "v3c-tracing-hi",
        "v3c-tracing-bn",
        "v3c-audio-studio",
        "v3c-bootstrap",
    ]
    if 'id="v3c-tour"' in html:
        order_ids.append("v3c-tour")
    positions = [html.rfind(f'<script id="{sid}">') for sid in order_ids]
    for sid, pos in zip(order_ids, positions):
        if pos == -1 or pos >= body_end:
            raise RuntimeError(f"Script <script id=\"{sid}\"> missing or after </body>")
    if positions != sorted(positions):
        raise RuntimeError(f"Script load order invalid: {list(zip(order_ids, positions))}")
    print("[PASS] Strict <body> script order:", " -> ".join(f"#{s}" for s in order_ids))

    # 4. JS brace balance on all Option C scripts
    for sid in order_ids[1:]:
        blk = extract_tag_block(html, "script", sid)
        inner_js = re.sub(r"^<script\b[^>]*>|</script>$", "", blk)
        check_js_balance(inner_js, sid)
        if re.search(r"^\s*(?:import|export)\s+", inner_js, re.M):
            raise RuntimeError(f"ES module import/export detected in #{sid}")
    print("[PASS] JS brace/delimiter balance & zero ES modules across all 6 Option C scripts")

    # 5. Zero external CDNs (<script src=http...>, <link href=http...>)
    ext = re.findall(r'<(?:script|link)\b[^>]+(?:src|href)=["\']https?://[^"\']+', html, re.I)
    if ext:
        raise RuntimeError(f"External CDN resource detected: {ext}")
    print("[PASS] Zero external CDN scripts or stylesheets")

    # 6. Zero duplicate DOM IDs (outside <script> and <style>)
    markup_only = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", html)
    markup_only = re.sub(r"<style\b[^>]*>[\s\S]*?</style>", "", markup_only)
    dom_ids = re.findall(r'\bid=["\']([^"\']+)["\']', markup_only)
    dups = {k: v for k, v in Counter(dom_ids).items() if v > 1}
    if dups:
        raise RuntimeError(f"Duplicate DOM IDs found: {dups}")
    print(f"[PASS] Zero duplicate DOM IDs ({len(dom_ids)} unique elements)")


def main() -> None:
    for p in (BASE_FILE, PART_C1, PART_C2, PART_C3A, PART_C3B, PART_C4):
        if not p.exists():
            sys.exit(f"ERROR: Missing required input file: {p}")

    base_html = BASE_FILE.read_text(encoding="utf-8")
    orig_audio_sha = get_embedded_audio_sha256(base_html)

    c1_html = PART_C1.read_text(encoding="utf-8")
    v3c_styles = patch_c1_styles(extract_tag_block(c1_html, "style", "v3c-styles"))

    # Use <script id="v3c-core"> from partC1-core.html if present; otherwise inject canonical V3C_CORE_SCRIPT
    v3c_core = V3C_CORE_SCRIPT
    if 'id="v3c-core"' in c1_html:
        print("[INFO] Using canonical patched #v3c-core (with polymorphic bookmarks/tracing + 3-tier backup)")
    else:
        print("[PATCH] partC1-core.html was missing <script id=\"v3c-core\"> — injecting complete #v3c-core")

    v3c_c2 = patch_c2(extract_tag_block(PART_C2.read_text(encoding="utf-8"), "script", "v3c-wordbook-search"))
    v3c_c3a = patch_c3a(extract_tag_block(PART_C3A.read_text(encoding="utf-8"), "script", "v3c-tracing-hi"))
    v3c_c3b = extract_tag_block(PART_C3B.read_text(encoding="utf-8"), "script", "v3c-tracing-bn")

    survival_pack = None
    if SURVIVAL_PACK_JSON.exists():
        survival_pack = json.loads(SURVIVAL_PACK_JSON.read_text(encoding="utf-8"))
        print(f"[INFO] Merging {len(survival_pack)} survival audio clips from {SURVIVAL_PACK_JSON.name}")
    else:
        print(f"[INFO] {SURVIVAL_PACK_JSON.name} not found — keeping offline fallback slot ready")

    v3c_c4 = patch_c4(extract_tag_block(PART_C4.read_text(encoding="utf-8"), "script", "v3c-audio-studio"), survival_pack)

    out = base_html

    # 0. Make "Save my choices for next time" actually skip #languageModal on future opens
    out = require_replace(
        out,
        "      if($('rememberLanguage').checked){try{localStorage.setItem('hindiBanglaLearningLanguage',chosenLearningLanguage);localStorage.setItem('hindiBanglaReadingLanguage',chosenLanguage);}catch(e){}}",
        "      if($('rememberLanguage').checked){try{localStorage.setItem('hindiBanglaLearningLanguage',chosenLearningLanguage);localStorage.setItem('hindiBanglaReadingLanguage',chosenLanguage);localStorage.setItem('hindiBanglaRememberChoice','1');}catch(e){}}else{try{localStorage.removeItem('hindiBanglaRememberChoice');}catch(e){}}",
        "Remember language choice flag on Continue",
    )
    out = require_replace(
        out,
        "    // Ask on every fresh page opening, while preselecting the last saved choices.\n    $('languageModal').hidden=false;",
        "    // Skip the opening modal when the user checked \"Save my choices for next time\".\n    let skipLanguageModal=false;\n    try{\n      const remembered=localStorage.getItem('hindiBanglaRememberChoice')==='1';\n      const savedTarget=localStorage.getItem('hindiBanglaLearningLanguage');\n      const savedLanguage=localStorage.getItem('hindiBanglaReadingLanguage');\n      if(remembered&&['hi','bn'].includes(savedTarget)&&allowedDisplayLanguages(savedTarget).includes(savedLanguage)){skipLanguageModal=true;}\n    }catch(e){}\n    $('languageModal').hidden=skipLanguageModal;",
        "Auto-skip language modal on startup when remembered",
    )

    # 1. Inject <style id="v3c-styles"> right before </head> (after #v2b-styles)
    head_idx = out.rfind("</head>")
    if head_idx == -1:
        raise RuntimeError("</head> not found")
    out = out[:head_idx] + "\n" + v3c_styles + "\n" + out[head_idx:]

    # 2. Inject header 🔍 search button right before #printTop
    out = require_replace(
        out,
        '        <button class="btn btn-outline print-top" type="button" id="printTop"',
        HEADER_SEARCH_BTN + '        <button class="btn btn-outline print-top" type="button" id="printTop"',
        "Header search button before #printTop",
    )

    # 3. Append 3 new Study Studio tabs after #v2b-tab-dashboard
    dash_tab_anchor = """          <button type="button" class="v2b-studio-tab" role="tab" id="v2b-tab-dashboard" data-v2b-tab="dashboard" aria-selected="false" aria-controls="v2b-panel-dashboard">
            <span class="v2b-tab-icon" aria-hidden="true">📊</span>
            <span class="v2b-tab-label" data-v2b-i18n="tabDashboard">Dashboard</span>
          </button>"""
    out = require_replace(out, dash_tab_anchor, dash_tab_anchor + "\n" + NEW_STUDIO_TABS, "3 new Study Studio tabs")

    # 4. Append 3 new Study Studio panels after #v2b-panel-dashboard
    dash_panel_anchor = '          <div class="v2b-studio-panel" role="tabpanel" id="v2b-panel-dashboard" aria-labelledby="v2b-tab-dashboard" hidden></div>'
    out = require_replace(out, dash_panel_anchor, dash_panel_anchor + "\n" + NEW_STUDIO_PANELS, "3 new Study Studio panels")

    # 5. Inject all 6 Option C scripts right before the FINAL </body> (strictly after #v2b-bootstrap)
    body_idx = out.rfind("</body>")
    if body_idx == -1 or body_idx < out.rfind('id="v2b-bootstrap"'):
        raise RuntimeError("Final </body> after #v2b-bootstrap not found")

    scripts_to_bundle = [v3c_core, v3c_c2, v3c_c3a, v3c_c3b, v3c_c4, V3C_BOOTSTRAP_SCRIPT]
    if PART_C5.exists():
        v3c_tour = extract_tag_block(PART_C5.read_text(encoding="utf-8"), "script", "v3c-tour")
        scripts_to_bundle.append(v3c_tour)
        print("[INFO] Including optional feature tour from partC5-tour.html")

    bundle = "\n\n".join(scripts_to_bundle)
    out = out[:body_idx] + "\n" + bundle + "\n" + out[body_idx:]

    # 6. Verify everything before writing
    verify_output(out, orig_audio_sha)

    OUT_FILE.write_text(out, encoding="utf-8")
    print(f"[DONE] Wrote {OUT_FILE.name} ({OUT_FILE.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()