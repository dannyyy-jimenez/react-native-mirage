import * as React from 'react';
import {Platform, StyleSheet, Text, View} from 'react-native';
import {useSafeAreaInsets} from 'react-native-safe-area-context';

const ios = Platform.OS === 'ios';

export default function DeviceFixture() {
  const insets = useSafeAreaInsets();

  return (
    <View style={styles.viewport}>
      <View
        style={[
          styles.content,
          {
            top: insets.top,
            right: insets.right,
            bottom: insets.bottom,
            left: insets.left,
          },
        ]}>
        <View style={[styles.header, ios ? styles.iosHeader : styles.androidHeader]}>
          <Text style={styles.headerLabel}>Journey plan</Text>
        </View>
        <View style={styles.progress}>
          <View style={styles.progressComplete} />
          <View style={styles.progressRemaining} />
        </View>
        <View style={styles.body}>
          <View style={styles.routeMarker} />
          <Text style={styles.overline}>UPCOMING DEPARTURE</Text>
          <Text style={styles.title}>North Station</Text>
          <Text style={styles.description}>Board at platform 4. Service runs every 15 minutes.</Text>
          <View style={styles.details}>
            <View style={styles.detail}>
              <Text style={styles.overline}>DEPARTURE</Text>
              <Text style={styles.value}>09:30</Text>
            </View>
            <View style={styles.detail}>
              <Text style={styles.overline}>ARRIVAL</Text>
              <Text style={styles.value}>09:52</Text>
            </View>
          </View>
        </View>
        <View style={styles.footer}>
          <Text style={styles.footerLabel}>View station map</Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  viewport: {flex: 1, backgroundColor: '#101820'},
  content: {position: 'absolute', backgroundColor: '#F3F6FB'},
  header: {height: 56, justifyContent: 'center', paddingHorizontal: 28},
  iosHeader: {backgroundColor: '#254B9A'},
  androidHeader: {backgroundColor: '#287848'},
  headerLabel: {color: '#FFFFFF', fontSize: 22, fontWeight: '700'},
  progress: {height: 12, flexDirection: 'row'},
  progressComplete: {flex: 1, backgroundColor: '#F5B041'},
  progressRemaining: {flex: 2, backgroundColor: '#ADB9D2'},
  body: {flex: 1, position: 'relative', padding: 28},
  routeMarker: {
    position: 'absolute',
    left: 12.25,
    top: 1.25,
    width: 6.5,
    height: 7.5,
    backgroundColor: '#C64236',
  },
  overline: {color: '#495570', fontSize: 12, fontWeight: '700', letterSpacing: 1},
  title: {color: '#172442', fontSize: 36, fontWeight: '700', marginVertical: 8},
  description: {color: '#495570', fontSize: 16, lineHeight: 24},
  details: {marginTop: 28, flexDirection: 'row', gap: 12},
  detail: {
    flex: 1,
    minHeight: 88,
    padding: 12,
    borderColor: '#ADB9D2',
    borderWidth: 1,
    borderRadius: 12,
    backgroundColor: '#FFFFFF',
  },
  value: {color: '#172442', fontSize: 24, fontWeight: '700', marginTop: 4},
  footer: {height: 64, justifyContent: 'center', alignItems: 'center', backgroundColor: '#172442'},
  footerLabel: {color: '#FFFFFF', fontSize: 16, fontWeight: '700'},
});
