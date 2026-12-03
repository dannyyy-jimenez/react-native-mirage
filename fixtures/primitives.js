const React = require('react');
const {Image, Text, View} = require('react-native');
const Fantom = require('@react-native/fantom');
const {record} = require('./capture');
const NativeFantom = require('../../packages/react-native/src/private/testing/fantom/specs/NativeFantom').default;
const font = require('dejavu-fonts-ttf/ttf/DejaVuSerif.ttf');

// A public two-color pixel pattern, encoded as a local PNG data URI.
const pattern = {uri: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAGElEQVR4nGNIPrxdJK4MQjLAWUCSAacMADqyFimkW55WAAAAAElFTkSuQmCC'};

exports.default = function capture(output) {
  NativeFantom.registerFont(Image.resolveAssetSource(font).uri);
  const root = Fantom.createRoot({viewportWidth: 320, viewportHeight: 216, devicePixelRatio: 1});
  record('sync_render_and_mount', () => Fantom.runTask(() => root.render(
    <View style={{flex: 1, backgroundColor: '#edf2f5', padding: 20, gap: 12}}>
      <Text style={{fontFamily: 'DejaVu Serif', fontSize: 26, color: '#10243d'}}>Fantom on Linux</Text>
      <View style={{flexDirection: 'row', gap: 10, height: 108}}>
        <View style={{flex: 2, backgroundColor: '#ffffff', borderWidth: 2, borderColor: '#38898a',
          borderRadius: 18, overflow: 'hidden', padding: 10}}>
          <Text style={{fontWeight: '700', color: '#10243d'}}>Nested layout</Text>
          <Text style={{fontStyle: 'italic', color: '#3e5864'}}>CPU Skia</Text>
          <View style={{position: 'absolute', width: 70, height: 35, right: -10, bottom: -8,
            borderRadius: 14, backgroundColor: '#ed9568'}} />
        </View>
        <View style={{flex: 1, borderRadius: 18, overflow: 'hidden'}}>
          <Image source={pattern} resizeMode="cover" style={{width: '100%', height: '100%'}} />
        </View>
      </View>
    </View>,
  )));
  const screenshot = record('rasterization', () => root.takeScreenshot());
  if (!screenshot.isEqual(root.takeScreenshot())) {
    throw new Error('Unchanged mounted tree produced different pixels.');
  }
  record('png_encode_and_write', () => screenshot.saveToFile(output));
  root.destroy();
};
