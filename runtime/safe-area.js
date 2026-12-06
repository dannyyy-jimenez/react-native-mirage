const React = require('react');
const {Dimensions, View} = require('react-native');
const fill = {flex: 1};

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

function ProfileSafeAreaProvider({initialMetrics, children}) {
  return React.createElement(
    SafeAreaFrameContext.Provider, {value: initialMetrics.frame},
    React.createElement(SafeAreaInsetsContext.Provider, {value: initialMetrics.insets}, children),
  );
}

function SafeAreaProvider({
  initialMetrics, initialSafeAreaInsets, children, style, onInsetsChange: _onInsetsChange, ...viewProps
}) {
  const parentInsets = React.useContext(SafeAreaInsetsContext);
  const parentFrame = React.useContext(SafeAreaFrameContext);
  const [metrics] = React.useState(() => {
    const {width, height} = Dimensions.get('window');
    return {
      insets: initialMetrics?.insets ?? initialSafeAreaInsets ?? parentInsets,
      frame: initialMetrics?.frame ?? parentFrame ?? {x: 0, y: 0, width, height},
    };
  });
  return React.createElement(View, {...viewProps, style: [fill, style]},
    metrics.insets == null ? null :
      React.createElement(ProfileSafeAreaProvider, {initialMetrics: metrics}, children));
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
  SafeAreaInsetsContext, SafeAreaFrameContext, ProfileSafeAreaProvider, SafeAreaProvider, SafeAreaView,
  SafeAreaConsumer: SafeAreaInsetsContext.Consumer, useSafeAreaInsets, useSafeAreaFrame,
});
