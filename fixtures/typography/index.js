import * as React from 'react';
import Specimen from './Specimen';

const faces = {
  regular: {fontFamily: 'DejaVu Sans', fontWeight: '400'},
  bold: {fontFamily: 'DejaVu Sans', fontWeight: '700'},
};

export default function Screen() {
  return <Specimen faces={faces} />;
}
