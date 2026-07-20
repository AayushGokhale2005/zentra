import CodeMirror from '@uiw/react-codemirror'
import { python } from '@codemirror/lang-python'
import { HighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { EditorView } from '@codemirror/view'
import { tags as t } from '@lezer/highlight'
import { useMemo } from 'react'
import { useTheme } from '../context/ThemeContext'

const lightHighlight = HighlightStyle.define([
  { tag: t.keyword, color: '#0550ae', fontWeight: '650' },
  { tag: t.controlKeyword, color: '#0550ae', fontWeight: '650' },
  { tag: t.operatorKeyword, color: '#0550ae' },
  { tag: t.definitionKeyword, color: '#0550ae', fontWeight: '650' },
  { tag: t.moduleKeyword, color: '#0550ae', fontWeight: '650' },
  { tag: t.string, color: '#0a3069' },
  { tag: t.special(t.string), color: '#0a3069' },
  { tag: t.number, color: '#0550ae' },
  { tag: t.bool, color: '#0550ae' },
  { tag: t.null, color: '#0550ae' },
  { tag: t.comment, color: '#8b909b', fontStyle: 'italic' },
  { tag: t.lineComment, color: '#8b909b', fontStyle: 'italic' },
  { tag: t.blockComment, color: '#8b909b', fontStyle: 'italic' },
  { tag: t.function(t.variableName), color: '#8250df' },
  { tag: t.function(t.propertyName), color: '#8250df' },
  { tag: t.definition(t.variableName), color: '#953800' },
  { tag: t.variableName, color: '#1f2328' },
  { tag: t.propertyName, color: '#953800' },
  { tag: t.className, color: '#116329' },
  { tag: t.typeName, color: '#116329' },
  { tag: t.namespace, color: '#116329' },
  { tag: t.operator, color: '#5c606a' },
  { tag: t.punctuation, color: '#5c606a' },
  { tag: t.bracket, color: '#5c606a' },
  { tag: t.meta, color: '#5c606a' },
  { tag: t.self, color: '#0550ae' },
])

const darkHighlight = HighlightStyle.define([
  { tag: t.keyword, color: '#79c0ff', fontWeight: '650' },
  { tag: t.controlKeyword, color: '#79c0ff', fontWeight: '650' },
  { tag: t.operatorKeyword, color: '#79c0ff' },
  { tag: t.definitionKeyword, color: '#79c0ff', fontWeight: '650' },
  { tag: t.moduleKeyword, color: '#79c0ff', fontWeight: '650' },
  { tag: t.string, color: '#a5d6ff' },
  { tag: t.special(t.string), color: '#a5d6ff' },
  { tag: t.number, color: '#79c0ff' },
  { tag: t.bool, color: '#79c0ff' },
  { tag: t.null, color: '#79c0ff' },
  { tag: t.comment, color: '#6f7582', fontStyle: 'italic' },
  { tag: t.lineComment, color: '#6f7582', fontStyle: 'italic' },
  { tag: t.blockComment, color: '#6f7582', fontStyle: 'italic' },
  { tag: t.function(t.variableName), color: '#d2a8ff' },
  { tag: t.function(t.propertyName), color: '#d2a8ff' },
  { tag: t.definition(t.variableName), color: '#ffa657' },
  { tag: t.variableName, color: '#eceef2' },
  { tag: t.propertyName, color: '#ffa657' },
  { tag: t.className, color: '#7ee787' },
  { tag: t.typeName, color: '#7ee787' },
  { tag: t.namespace, color: '#7ee787' },
  { tag: t.operator, color: '#9aa0ab' },
  { tag: t.punctuation, color: '#9aa0ab' },
  { tag: t.bracket, color: '#9aa0ab' },
  { tag: t.meta, color: '#9aa0ab' },
  { tag: t.self, color: '#79c0ff' },
])

const lightChrome = EditorView.theme(
  {
    '&': {
      backgroundColor: '#fcfdfe',
      color: '#1f2328',
      height: '100%',
      fontSize: '0.84rem',
    },
    '.cm-content': {
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
      caretColor: '#121317',
      padding: '0.85rem 0',
      lineHeight: '1.55',
    },
    '.cm-scroller': {
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
      lineHeight: '1.55',
    },
    '&.cm-focused': { outline: 'none' },
    '.cm-gutters': {
      backgroundColor: '#f4f5f7',
      color: '#8b909b',
      border: 'none',
      borderRight: '1px solid #e2e4ea',
    },
    '.cm-activeLineGutter': { backgroundColor: '#eceef2', color: '#121317' },
    '.cm-activeLine': { backgroundColor: 'rgba(18, 19, 23, 0.04)' },
    '.cm-selectionBackground, ::selection': { backgroundColor: 'rgba(18, 19, 23, 0.12) !important' },
    '.cm-cursor, .cm-dropCursor': { borderLeftColor: '#121317' },
  },
  { dark: false },
)

const darkChrome = EditorView.theme(
  {
    '&': {
      backgroundColor: '#141518',
      color: '#eceef2',
      height: '100%',
      fontSize: '0.84rem',
    },
    '.cm-content': {
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
      caretColor: '#eceef2',
      padding: '0.85rem 0',
      lineHeight: '1.55',
    },
    '.cm-scroller': {
      fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
      lineHeight: '1.55',
    },
    '&.cm-focused': { outline: 'none' },
    '.cm-gutters': {
      backgroundColor: '#121317',
      color: '#6f7582',
      border: 'none',
      borderRight: '1px solid #2a2c33',
    },
    '.cm-activeLineGutter': { backgroundColor: '#1c1d22', color: '#eceef2' },
    '.cm-activeLine': { backgroundColor: 'rgba(255, 255, 255, 0.04)' },
    '.cm-selectionBackground, ::selection': { backgroundColor: 'rgba(255, 255, 255, 0.12) !important' },
    '.cm-cursor, .cm-dropCursor': { borderLeftColor: '#eceef2' },
  },
  { dark: true },
)

export function CodeEditor({
  value,
  onChange,
  readOnly = false,
  ariaLabel = 'Code editor',
}: {
  value: string
  onChange?: (value: string) => void
  readOnly?: boolean
  ariaLabel?: string
}) {
  const { isDark } = useTheme()
  const extensions = useMemo(
    () => [
      python(),
      syntaxHighlighting(isDark ? darkHighlight : lightHighlight),
      isDark ? darkChrome : lightChrome,
      EditorView.lineWrapping,
    ],
    [isDark],
  )

  return (
    <div className="code-editor-wrap">
      <CodeMirror
        value={value}
        height="100%"
        theme="none"
        extensions={extensions}
        basicSetup={{
          lineNumbers: true,
          foldGutter: false,
          highlightActiveLine: true,
          highlightSelectionMatches: true,
          bracketMatching: true,
          autocompletion: false,
          indentOnInput: true,
          syntaxHighlighting: false,
        }}
        editable={!readOnly}
        onChange={(next) => onChange?.(next)}
        aria-label={ariaLabel}
      />
    </div>
  )
}
