import React, { useMemo } from 'react';
import katex from 'katex';

export function parseMathSegments(input) {
  const text = String(input ?? '');
  const segments = [];
  let buffer = '';
  let i = 0;

  while (i < text.length) {
    const ch = text[i];

    if (ch === '\\' && text[i + 1] === '$') {
      buffer += '$';
      i += 2;
      continue;
    }

    if (ch === '$' && text[i + 1] === '$') {
      if (buffer) {
        segments.push({ type: 'text', value: buffer });
        buffer = '';
      }
      const closeIdx = text.indexOf('$$', i + 2);
      if (closeIdx === -1) {
        segments.push({ type: 'text', value: text.slice(i) });
        return segments;
      }
      segments.push({ type: 'display', value: text.slice(i + 2, closeIdx).trim() });
      i = closeIdx + 2;
      continue;
    }

    if (ch === '$') {
      if (buffer) {
        segments.push({ type: 'text', value: buffer });
        buffer = '';
      }
      let closeIdx = -1;
      for (let j = i + 1; j < text.length; j += 1) {
        if (text[j] === '\\' && text[j + 1] === '$') {
          j += 1;
          continue;
        }
        if (text[j] === '$') {
          closeIdx = j;
          break;
        }
      }
      if (closeIdx === -1) {
        segments.push({ type: 'text', value: text.slice(i) });
        return segments;
      }
      segments.push({ type: 'inline', value: text.slice(i + 1, closeIdx).trim() });
      i = closeIdx + 1;
      continue;
    }

    buffer += ch;
    i += 1;
  }

  if (buffer) {
    segments.push({ type: 'text', value: buffer });
  }

  return segments;
}

function escapeHtml(raw) {
  return String(raw)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function renderInlineEmphasis(rawText, keyPrefix) {
  const str = String(rawText ?? '');
  if (!str.includes('**')) {
    return str;
  }
  const parts = str.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return <strong key={`${keyPrefix}-b-${i}`}>{part.slice(2, -2)}</strong>;
    }
    return <React.Fragment key={`${keyPrefix}-t-${i}`}>{part}</React.Fragment>;
  });
}

/**
 * Pure utility for rendering mixed Arabic/English text with inline $...$
 * and display $$...$$ math blocks into LTR-isolated HTML strings.
 */
export function renderMathToHtml(input) {
  const segments = parseMathSegments(input);
  return segments
    .map((seg) => {
      if (seg.type === 'text') {
        return escapeHtml(seg.value).replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
      }
      const displayMode = seg.type === 'display';
      const html = katex.renderToString(seg.value, {
        displayMode,
        throwOnError: false,
        strict: 'warn',
      });
      return displayMode
        ? `<div class="math-display" dir="ltr">${html}</div>`
        : `<span class="math-inline" dir="ltr">${html}</span>`;
    })
    .join('');
}

export default function MathText({ text, className = '', as: Component = 'span', dir }) {
  const segments = useMemo(() => parseMathSegments(text), [text]);

  return (
    <Component className={className} dir={dir}>
      {segments.map((seg, idx) => {
        if (seg.type === 'text') {
          return (
            <React.Fragment key={idx}>
              {renderInlineEmphasis(seg.value, idx)}
            </React.Fragment>
          );
        }
        const displayMode = seg.type === 'display';
        try {
          const html = katex.renderToString(seg.value, {
            displayMode,
            throwOnError: false,
            strict: 'warn',
          });
          return displayMode ? (
            <div
              key={idx}
              className="math-display"
              dir="ltr"
              style={{ direction: 'ltr', unicodeBidi: 'isolate' }}
              dangerouslySetInnerHTML={{ __html: html }}
            />
          ) : (
            <span
              key={idx}
              className="math-inline"
              dir="ltr"
              style={{ direction: 'ltr', unicodeBidi: 'isolate' }}
              dangerouslySetInnerHTML={{ __html: html }}
            />
          );
        } catch {
          return (
            <span
              key={idx}
              className="math-error"
              dir="ltr"
              style={{ direction: 'ltr', unicodeBidi: 'isolate' }}
            >
              {seg.value}
            </span>
          );
        }
      })}
    </Component>
  );
}
