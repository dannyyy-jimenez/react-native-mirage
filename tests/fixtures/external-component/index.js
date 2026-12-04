import React from 'react';
import {Platform} from 'react-native';
import RouteBadge from './RouteBadge';

if (typeof global.nativeFabricUIManager?.createNode !== 'function') {
  throw new Error('The external component requires an active Fabric runtime.');
}
if (Platform.OS !== 'ios' || Platform.Version !== '27.0') {
  throw new Error('The external component did not read the expected iOS profile.');
}

export default function Scenario() {
  return <RouteBadge route="Green Line" />;
}
