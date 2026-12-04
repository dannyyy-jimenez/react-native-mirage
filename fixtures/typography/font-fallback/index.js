import * as React from 'react';
import {Text, View} from 'react-native';

export default function FallbackFixture() {
  return (
    <View style={{flex: 1, backgroundColor: 'white'}}>
      <Text style={{fontFamily: 'DejaVu Sans', fontSize: 42}}>สวัสดี</Text>
    </View>
  );
}
