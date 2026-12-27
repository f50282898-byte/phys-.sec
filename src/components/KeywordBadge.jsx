import React, { useMemo, useState } from 'react';
import MathText from './MathText.jsx';
import glossaryData from '../data/glossary.json';

function normalizeTerm(value) {
  return String(value || '')
    .trim()
    .toLowerCase();
}

export function lookupGlossaryEntry(term, entries = glossaryData) {
  const target = normalizeTerm(term);
  if (!target || !Array.isArray(entries)) {
    return null;
  }
  return entries.find((item) => normalizeTerm(item.termEn) === target) || null;
}

export function findMatchingKeywords(text, chapter = null, entries = glossaryData) {
  if (!text || !Array.isArray(entries) || entries.length === 0) {
    return [];
  }
  const lower = String(text).toLowerCase();
  const seen = new Set();
  const matched = [];

  for (const item of entries) {
    if (!item || !item.termEn) {
      continue;
    }
    if (chapter && item.chapter && item.chapter !== chapter && item.chapter !== 'all') {
      continue;
    }
    const key = normalizeTerm(item.termEn);
    if (!key || seen.has(key)) {
      continue;
    }
    if (lower.includes(key)) {
      seen.add(key);
      matched.push(item);
    }
  }
  return matched;
}

/**
 * Clean bilingual keyword highlight badge:
 * English term -> Arabic meaning + optional equation trigger.
 */
export function KeywordBadge({
  termEn,
  meaningAr,
  equationTrigger,
  examTipAr,
  entries = glossaryData,
}) {
  const [expanded, setExpanded] = useState(false);

  const resolved = useMemo(() => {
    const fromGlossary = lookupGlossaryEntry(termEn, entries);
    return {
      termEn: termEn || fromGlossary?.termEn || '',
      meaningAr: meaningAr || fromGlossary?.meaningAr || '',
      equationTrigger: equationTrigger || fromGlossary?.equationTrigger || '',
      examTipAr: examTipAr || fromGlossary?.examTipAr || '',
    };
  }, [termEn, meaningAr, equationTrigger, examTipAr, entries]);

  if (!resolved.termEn) {
    return null;
  }

  const hasDetails = Boolean(resolved.equationTrigger || resolved.examTipAr);

  return (
    <span className="kw-badge-wrap">
      <button
        type="button"
        className={`kw-badge ${expanded ? 'kw-badge--open' : ''}`}
        onClick={() => hasDetails && setExpanded((prev) => !prev)}
        aria-expanded={hasDetails ? expanded : undefined}
        title={hasDetails ? 'اضغط لعرض القانون المرتبط بالمصطلح' : undefined}
      >
        <span className="kw-badge__en" dir="ltr">
          {resolved.termEn}
        </span>
        {resolved.meaningAr && (
          <>
            <span className="kw-badge__sep">←</span>
            <span className="kw-badge__ar">{resolved.meaningAr}</span>
          </>
        )}
      </button>
      {expanded && hasDetails && (
        <span className="kw-badge__detail">
          {resolved.equationTrigger && (
            <span className="kw-badge__eq">
              <MathText text={resolved.equationTrigger} />
            </span>
          )}
          {resolved.examTipAr && (
            <span className="kw-badge__tip">{resolved.examTipAr}</span>
          )}
        </span>
      )}
    </span>
  );
}

export function KeywordGlossaryStrip({ text, chapter = null, explicitKeywords = [] }) {
  const items = useMemo(() => {
    if (Array.isArray(explicitKeywords) && explicitKeywords.length > 0) {
      return explicitKeywords.map((kw) =>
        typeof kw === 'string' ? { termEn: kw } : kw
      );
    }
    return findMatchingKeywords(text, chapter);
  }, [text, chapter, explicitKeywords]);

  if (!items.length) {
    return null;
  }

  return (
    <div className="kw-strip" aria-label="مصطلحات الامتحان المفتاحية">
      <span className="kw-strip__label">مصطلحات مفتاحية:</span>
      <div className="kw-strip__items">
        {items.map((kw, idx) => (
          <KeywordBadge
            key={`${kw.termEn || idx}_${idx}`}
            termEn={kw.termEn}
            meaningAr={kw.meaningAr}
            equationTrigger={kw.equationTrigger}
            examTipAr={kw.examTipAr}
          />
        ))}
      </div>
    </div>
  );
}

export default KeywordBadge;
