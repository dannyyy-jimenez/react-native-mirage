import * as React from 'react';
import {
  Image,
  Pressable,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from 'react-native';
import {useSafeAreaInsets} from 'react-native-safe-area-context';
import suite from './suite.json';
import {checker} from './asset.js';

const ink = '#172442';
const blue = '#254B9A';
const gold = '#F5B041';
const pale = '#DBE6FA';
const sample = 'Walk north past track four and take the ramp.';
const tile = {height: 30, width: 42, backgroundColor: blue};
const title = {color: ink, fontSize: 14, fontWeight: '700'};
const text = {color: ink, fontSize: 14};

function Block({style}) {
  return <View style={[tile, style]} />;
}

function report(kind, name, value) {
  console.log('MIRAGE_FIDELITY ' + JSON.stringify({kind, name, value}));
}

function Label({children, style, lines, measure}) {
  return (
    <Text
      numberOfLines={lines}
      style={[text, style]}
      onLayout={
        measure
          ? (event) => report('layout', measure, event.nativeEvent.layout)
          : undefined
      }
      onTextLayout={
        measure
          ? (event) => report('lines', measure, event.nativeEvent.lines)
          : undefined
      }
    >
      {children}
    </Text>
  );
}

function Picture({mode, style}) {
  return (
    <Image
      source={{uri: checker}}
      resizeMode={mode}
      style={[{width: 96, height: 52, backgroundColor: pale}, style]}
    />
  );
}

function Content({name}) {
  switch (name) {
    case 'solid-fill':
      return <Block style={{width: 112, height: 54}} />;
    case 'nested-view':
      return (
        <View style={{padding: 9, backgroundColor: pale}}>
          <Block />
        </View>
      );
    case 'row-flex':
      return (
        <View style={styles.row}>
          <Block style={{flex: 1}} />
          <Block style={{flex: 2, backgroundColor: gold}} />
        </View>
      );
    case 'column-flex':
      return (
        <View style={{height: 64}}>
          <Block style={{flex: 1}} />
          <Block style={{flex: 2, backgroundColor: gold}} />
        </View>
      );
    case 'absolute-offset':
      return (
        <View style={{height: 64, backgroundColor: pale}}>
          <Block style={{position: 'absolute', left: 29.25, top: 12.5}} />
        </View>
      );
    case 'uniform-border':
      return (
        <Block
          style={{height: 54, width: 100, borderWidth: 4, borderColor: gold}}
        />
      );
    case 'rounded-border':
      return (
        <Block
          style={{
            height: 54,
            width: 100,
            borderWidth: 3,
            borderColor: gold,
            borderRadius: 18,
          }}
        />
      );
    case 'overflow-hidden':
      return (
        <View
          style={{
            width: 104,
            height: 54,
            borderRadius: 18,
            overflow: 'hidden',
            backgroundColor: pale,
          }}
        >
          <Block style={{width: 88, height: 48, left: 24, top: 20}} />
        </View>
      );
    case 'opacity-group':
      return (
        <View style={[styles.row, {backgroundColor: gold, padding: 8}]}>
          <Block style={{opacity: 0.45}} />
          <Block />
        </View>
      );
    case 'transform-rotate':
      return (
        <View style={{padding: 12}}>
          <Block style={{transform: [{rotate: '16deg'}]}} />
        </View>
      );
    case 'font-weight':
      return (
        <>
          <Label style={{fontWeight: '400'}}>North Station</Label>
          <Label style={{fontWeight: '700'}}>North Station</Label>
        </>
      );
    case 'line-wrap':
      return (
        <Label measure={name} style={{width: 108}}>
          {sample}
        </Label>
      );
    case 'line-height':
      return (
        <Label measure={name} style={{lineHeight: 23, width: 108}}>
          {sample}
        </Label>
      );
    case 'letter-spacing':
      return (
        <Label style={{letterSpacing: 2.4, fontSize: 17}}>PLATFORM 4</Label>
      );
    case 'center-alignment':
      return (
        <Label style={{textAlign: 'center', width: 130, backgroundColor: pale}}>
          North Station
        </Label>
      );
    case 'right-alignment':
      return (
        <Label style={{textAlign: 'right', width: 130, backgroundColor: pale}}>
          North Station
        </Label>
      );
    case 'nested-text':
      return (
        <Label>
          Depart <Text style={{fontWeight: '700', color: blue}}>09:30</Text>
          <Text style={{color: '#A83322'}}> · Delayed</Text>
        </Label>
      );
    case 'text-ellipsis':
      return (
        <Label measure={name} lines={1} style={{width: 108}}>
          {sample}
        </Label>
      );
    case 'rtl-text':
      return (
        <Label
          style={{
            writingDirection: 'rtl',
            textAlign: 'right',
            width: 130,
            backgroundColor: pale,
          }}
        >
          محطة الشمال ٤
        </Label>
      );
    case 'text-decoration':
      return (
        <Label style={{textDecorationLine: 'underline line-through'}}>
          Previous departure
        </Label>
      );
    case 'image-cover':
      return <Picture mode="cover" />;
    case 'image-contain':
      return <Picture mode="contain" />;
    case 'product-card':
      return (
        <View
          style={[
            styles.row,
            {alignItems: 'center', backgroundColor: pale, padding: 6},
          ]}
        >
          <Picture mode="cover" style={{width: 50, height: 48}} />
          <View>
            <Text style={title}>Day ticket</Text>
            <Label>$8.00</Label>
          </View>
        </View>
      );
    case 'form-field':
      return (
        <>
          <Label>Destination</Label>
          <TextInput
            editable={false}
            value="North Station"
            style={{
              backgroundColor: pale,
              color: ink,
              borderWidth: 1,
              borderColor: blue,
              height: 34,
              borderRadius: 6,
              paddingHorizontal: 8,
            }}
          />
        </>
      );
    case 'list-row':
      return (
        <View
          style={[
            styles.row,
            {
              justifyContent: 'space-between',
              padding: 8,
              backgroundColor: pale,
            },
          ]}
        >
          <Label>North Station</Label>
          <Label style={title}>09:30</Label>
        </View>
      );
    case 'error-state':
      return (
        <View style={{padding: 8, borderRadius: 6, backgroundColor: '#FEE5DF'}}>
          <Label style={{color: '#8F2516'}}>Service interrupted</Label>
          <Label>Try again later</Label>
        </View>
      );
    case 'loading-state':
      return (
        <View style={{gap: 5}}>
          <Block
            style={{
              width: 112,
              height: 12,
              backgroundColor: pale,
              borderRadius: 6,
            }}
          />
          <Block
            style={{
              width: 72,
              height: 12,
              backgroundColor: pale,
              borderRadius: 6,
            }}
          />
        </View>
      );
    case 'segmented-control':
      return (
        <View
          style={[
            styles.row,
            {padding: 4, borderRadius: 6, backgroundColor: pale},
          ]}
        >
          {['Today', 'Later'].map((name, index) => (
            <View
              key={name}
              style={{
                padding: 6,
                borderRadius: 4,
                backgroundColor: index === 0 ? blue : pale,
              }}
            >
              <Label style={{color: index === 0 ? '#FFFFFF' : ink}}>
                {name}
              </Label>
            </View>
          ))}
        </View>
      );
    case 'complex-grid':
      return (
        <View style={{gap: 4}}>
          {[1, 2].map((row) => (
            <View key={row} style={styles.row}>
              {[1, 2, 3].map((col) => (
                <Block
                  key={col}
                  style={{
                    height: 24,
                    flex: col,
                    backgroundColor: col === row ? gold : blue,
                  }}
                />
              ))}
            </View>
          ))}
        </View>
      );
    case 'native-switch':
      return <Switch accessibilityLabel="Alerts" value disabled />;
    default:
      throw new Error('Unknown fidelity case: ' + name);
  }
}

export default function Sheet({
  pageIndex = 0,
  onNext,
  captureNativeSwitch = false,
}) {
  const insets = useSafeAreaInsets();
  const page = suite[pageIndex];
  return (
    <View style={styles.surface}>
      <View
        style={{
          position: 'absolute',
          top: insets.top + 8,
          left: 10,
          right: 10,
          height: 24,
        }}
      >
        <Text style={title}>{'Fidelity / ' + page.id}</Text>
      </View>
      {page.cases.map((name, index) => (
        <View
          key={name}
          style={[
            styles.card,
            {
              left: index % 2 === 0 ? 10 : 205,
              top: insets.top + 36 + Math.floor(index / 2) * 140,
            },
          ]}
        >
          <Text style={styles.cardLabel}>{name}</Text>
          {name === 'native-switch' && !captureNativeSwitch ? (
            <Label>Unsupported</Label>
          ) : (
            <Content name={name} />
          )}
        </View>
      ))}
      <Pressable
        testID="fidelity-next"
        accessibilityLabel="Next fidelity page"
        onPress={onNext}
        style={{
          position: 'absolute',
          bottom: insets.bottom + 7,
          right: 10,
          padding: 8,
          backgroundColor: pale,
        }}
      >
        <Text style={title}>Next page</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  surface: {flex: 1, backgroundColor: '#F3F6FB'},
  card: {
    position: 'absolute',
    width: 187,
    height: 122,
    padding: 10,
    backgroundColor: '#FFFFFF',
    borderColor: '#ADB9D2',
    borderWidth: 1,
    borderRadius: 8,
  },
  cardLabel: {...title, marginBottom: 8},
  row: {flexDirection: 'row', gap: 4},
});
