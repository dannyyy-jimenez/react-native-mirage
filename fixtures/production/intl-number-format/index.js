import * as React from 'react';
import {Text, View} from 'react-native';

function probeNumberFormat() {
  if (typeof globalThis.Intl?.NumberFormat !== 'function') {
    return {status: 'unavailable'};
  }

  try {
    const options = {style: 'currency', currency: 'USD'};
    const formatted = new Intl.NumberFormat('en-US', options).format(1234.5);
    return {
      status: formatted === '$1,234.50' ? 'matches-control' : 'unexpected-output',
      formatted,
    };
  } catch (error) {
    return {status: 'throws', errorName: error?.name ?? 'Error'};
  }
}

export default function IntlNumberFormatCapability() {
  const result = probeNumberFormat();
  console.log('MIRAGE_INTL_NUMBER_FORMAT ' + JSON.stringify(result));
  return (
    <View style={{flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#ffffff'}}>
      <Text>Intl.NumberFormat</Text>
      <Text>{result.status}</Text>
      {result.formatted != null ? <Text>{result.formatted}</Text> : null}
    </View>
  );
}
