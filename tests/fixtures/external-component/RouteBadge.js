import React from 'react';
import {Text, View} from 'react-native';

export default function RouteBadge({route}) {
  return (
    <View style={{flex: 1, backgroundColor: '#154769', padding: 16}}>
      <Text style={{fontSize: 20, fontWeight: '700', color: 'white'}}>
        {route}
      </Text>
    </View>
  );
}
