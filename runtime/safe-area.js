const React = require('react');
const {View} = require('react-native');

const SafeAreaInsetsContext = React.createContext(null);
const SafeAreaFrameContext = React.createContext(null);
const edges = ['top', 'right', 'bottom', 'left'];

function useValue(Context) {
  const value = React.useContext(Context);
  if (!value) throw new Error('No Mirage safe area provider is mounted.');
  return value;
}

function useSafeAreaInsets() {
  return useValue(SafeAreaInsetsContext);
}

function useSafeAreaFrame() {
  return useValue(SafeAreaFrameContext);
}

function SafeAreaProvider({initialMetrics, children, style}) {
  const parentInsets = React.useContext(SafeAreaInsetsContext);
  const parentFrame = React.useContext(SafeAreaFrameContext);
  return React.createElement(
    SafeAreaFrameContext.Provider, {value: initialMetrics?.frame ?? parentFrame},
    React.createElement(SafeAreaInsetsContext.Provider, {value: initialMetrics?.insets ?? parentInsets},
      style == null ? children : React.createElement(View, {style}, children)),
  );
}

function SafeAreaView({edges: active = edges, mode = 'padding', style, ...props}) {
  const {StyleSheet} = require('react-native');
  const insets = useSafeAreaInsets();
  const flat = StyleSheet.flatten(style) ?? {};
  const offsets = {};
  for (const edge of edges) {
    const behavior = Array.isArray(active) ? (active.includes(edge) ? 'additive' : 'off') : active[edge];
    if (!behavior || behavior === 'off') continue;
    const key = mode + edge[0].toUpperCase() + edge.slice(1);
    const axis = edge === 'top' || edge === 'bottom' ? 'Vertical' : 'Horizontal';
    const existing = flat[key] ?? flat[mode + axis] ?? flat[mode] ?? 0;
    if (typeof existing !== 'number') throw new Error('Mirage SafeAreaView requires numeric edge spacing.');
    offsets[key] = behavior === 'maximum' ? Math.max(existing, insets[edge]) : existing + insets[edge];
  }
  return React.createElement(View, {...props, style: [style, offsets]});
}

Object.defineProperty(exports, 'initialWindowMetrics', {
  enumerable: true,
  get: () => globalThis.__MIRAGE_INITIAL_WINDOW_METRICS__ ?? null,
});
Object.assign(exports, {
  SafeAreaInsetsContext, SafeAreaFrameContext, SafeAreaProvider, SafeAreaView,
  SafeAreaConsumer: SafeAreaInsetsContext.Consumer, useSafeAreaInsets, useSafeAreaFrame,
});
