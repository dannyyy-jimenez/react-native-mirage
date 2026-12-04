const React = require('react');
const {Text, View} = require('react-native');
const Fantom = require('@react-native/fantom');
const {record} = require('./capture');

exports.default = function capture(output) {
  const root = Fantom.createRoot({viewportWidth: 240, viewportHeight: 100, devicePixelRatio: 1});
  record('sync_render_and_mount', () => Fantom.runTask(() => root.render(
    <View style={{flex: 1, backgroundColor: '#10243d', padding: 20}}>
      <Text style={{color: '#ffffff', fontSize: 22, fontWeight: '700'}}>Mirage</Text>
    </View>,
  )));
  const screenshot = record('rasterization', () => root.takeScreenshot());
  record('png_encode_and_write', () => screenshot.saveToFile(output));
  root.destroy();
};
