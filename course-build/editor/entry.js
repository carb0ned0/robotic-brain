/* CodeMirror 6 for the course app. Exposes window.CM.create(parent, options).
   Colours come from the app's CSS variables, so light, dark and high contrast all follow Settings. */
import {EditorView, keymap, lineNumbers, highlightActiveLine, highlightActiveLineGutter, drawSelection, highlightSpecialChars} from '@codemirror/view';
import {EditorState, Compartment} from '@codemirror/state';
import {defaultKeymap, history, historyKeymap, indentWithTab, indentMore, indentLess, undo, redo, toggleComment} from '@codemirror/commands';
import {indentOnInput, bracketMatching, syntaxHighlighting, HighlightStyle, indentUnit, foldGutter, foldKeymap} from '@codemirror/language';
import {closeBrackets, closeBracketsKeymap, autocompletion, completionKeymap} from '@codemirror/autocomplete';
import {searchKeymap, highlightSelectionMatches} from '@codemirror/search';
import {python} from '@codemirror/lang-python';
import {tags as t} from '@lezer/highlight';

const hl = HighlightStyle.define([
  {tag: [t.keyword, t.controlKeyword, t.moduleKeyword, t.operatorKeyword, t.definitionKeyword], color: 'var(--tk-kw)', fontWeight: '600'},
  {tag: [t.string, t.special(t.string), t.regexp], color: 'var(--tk-str)'},
  {tag: [t.number, t.bool, t.null, t.atom], color: 'var(--tk-num)'},
  {tag: [t.comment, t.lineComment, t.blockComment], color: 'var(--tk-com)', fontStyle: 'italic'},
  {tag: [t.function(t.variableName), t.function(t.propertyName)], color: 'var(--tk-fn)'},
  {tag: [t.definition(t.variableName), t.definition(t.function(t.variableName)), t.className, t.definition(t.className)], color: 'var(--tk-def)', fontWeight: '600'},
  {tag: [t.self, t.special(t.variableName)], color: 'var(--tk-num)'},
  {tag: [t.operator, t.punctuation, t.bracket], color: 'var(--ink)'},
  {tag: t.invalid, color: 'var(--red)'}
]);

const theme = EditorView.theme({
  '&': {color: 'var(--ink)', backgroundColor: 'var(--code)', fontSize: 'calc(14.5px * var(--ts, 1))', height: '100%'},
  '.cm-scroller': {fontFamily: 'var(--mono)', lineHeight: '1.55', overflow: 'auto'},
  '.cm-content': {caretColor: 'var(--orange)', padding: '10px 0'},
  '.cm-cursor, .cm-dropCursor': {borderLeftColor: 'var(--orange)', borderLeftWidth: '2px'},
  '&.cm-focused': {outline: 'none'},
  '&.cm-focused .cm-selectionBackground, .cm-selectionBackground, .cm-content ::selection': {backgroundColor: 'var(--sel) !important'},
  '.cm-gutters': {backgroundColor: 'var(--code)', color: 'var(--muted)', border: 'none', borderRight: '1px solid var(--line)'},
  '.cm-activeLine': {backgroundColor: 'var(--active-line)'},
  '.cm-activeLineGutter': {backgroundColor: 'var(--active-line)', color: 'var(--ink)'},
  '.cm-matchingBracket': {backgroundColor: 'var(--yellow-t)', outline: '1px solid var(--line2)'},
  '.cm-tooltip': {backgroundColor: 'var(--bg)', color: 'var(--ink)', border: '1px solid var(--line2)', borderRadius: '8px'},
  '.cm-tooltip-autocomplete > ul > li[aria-selected]': {backgroundColor: 'var(--orange-t)', color: 'var(--ink)'},
  '.cm-panels': {backgroundColor: 'var(--bg2)', color: 'var(--ink)'},
  '.cm-foldPlaceholder': {backgroundColor: 'var(--bg2)', border: '1px solid var(--line2)', color: 'var(--muted)'}
});

function create(parent, o) {
  o = o || {};
  const ro = new Compartment(), wrap = new Compartment();
  const runKeys = keymap.of([
    {key: 'Mod-Enter', preventDefault: true, run: () => { if (o.onRun) o.onRun(); return true; }},
    {key: 'Shift-Enter', preventDefault: true, run: () => { if (o.onRun) { o.onRun(); return true; } return false; }},
    {key: 'Mod-s', preventDefault: true, run: () => { if (o.onSave) o.onSave(); return true; }}
  ]);
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc: o.doc || '',
      extensions: [
        runKeys,
        lineNumbers(), highlightActiveLineGutter(), highlightSpecialChars(), history(), foldGutter(), drawSelection(),
        indentUnit.of('    '), EditorState.tabSize.of(4), indentOnInput(), bracketMatching(), closeBrackets(), autocompletion({activateOnTyping: false}),
        highlightActiveLine(), highlightSelectionMatches(),
        keymap.of([...closeBracketsKeymap, ...defaultKeymap, ...searchKeymap, ...historyKeymap, ...foldKeymap, ...completionKeymap, indentWithTab]),
        python(), syntaxHighlighting(hl), theme,
        ro.of([EditorState.readOnly.of(!!o.readOnly), EditorView.editable.of(!o.readOnly)]),
        wrap.of(o.wrap ? EditorView.lineWrapping : []),
        EditorView.contentAttributes.of({'aria-label': o.label || 'Python code editor', autocapitalize: 'off', autocorrect: 'off', spellcheck: 'false'}),
        EditorView.updateListener.of(u => { if (u.docChanged && o.onChange) o.onChange(u.state.doc.toString()); })
      ]
    })
  });
  return {
    view,
    get: () => view.state.doc.toString(),
    set: (text) => view.dispatch({changes: {from: 0, to: view.state.doc.length, insert: text}}),
    focus: () => view.focus(),
    insert: (text) => { view.dispatch(view.state.replaceSelection(text)); view.focus(); },
    indent: () => { indentMore(view); view.focus(); },
    outdent: () => { indentLess(view); view.focus(); },
    comment: () => { toggleComment(view); view.focus(); },
    undo: () => { undo(view); view.focus(); },
    redo: () => { redo(view); view.focus(); },
    setReadOnly: (v) => view.dispatch({effects: ro.reconfigure([EditorState.readOnly.of(v), EditorView.editable.of(!v)])}),
    setWrap: (v) => view.dispatch({effects: wrap.reconfigure(v ? EditorView.lineWrapping : [])}),
    destroy: () => view.destroy()
  };
}

window.CM = {create, version: '6'};
