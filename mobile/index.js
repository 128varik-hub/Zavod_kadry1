import { registerRootComponent } from 'expo';
import React, { useEffect, useRef, useState } from 'react';
import { Switch, PanResponder, BackHandler, ActivityIndicator, FlatList, View, Text, TextInput, Pressable, StyleSheet } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import initialData from './demo.json';


const STORAGE_KEY = 'factory-staff-v1';
const EMPTY = { name: '', shop: '', job: '', onShift: false };

function Button({ title, onPress, disabled = false, danger = false }) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [
        s.button,
        danger && s.danger,
        (pressed || disabled) && s.dimmed,
      ]}
    >
      <Text style={s.buttonText}>{title}</Text>
    </Pressable>
  );
}


function isStaffList(value) {
  return Array.isArray(value) &&
    value.every(row => row && typeof row.id === 'string' &&
      ['name', 'shop', 'job'].every(field => typeof row[field] === 'string')) &&
    new Set(value.map(row => row.id)).size === value.length;
}

function App() {

  const [data, setData] = useState(null);
  const [q, setQuery] = useState('');
  const [shop, setShop] = useState('');
  const [sort, setSort] = useState('asc');
  const [item, setItem] = useState(null);
  const [remove, setRemove] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');
  const [saving, setSaving] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);

  const savingRef = useRef(false);

  useEffect(() => {
    let active = true;
    async function loadData() {
      try {
        const raw = await AsyncStorage.getItem(STORAGE_KEY);
        const loaded = raw === null ? initialData : JSON.parse(raw);
        if (!isStaffList(loaded)) throw new Error('Invalid staff list');
        if (active) setData(loaded.map(row => ({
          ...row, onShift: row.onShift === true,
        })));
      } catch {
        if (active) setLoadError('Не удалось прочитать справочник. Попробуйте снова.');
      }
    }
    loadData();
    return () => { active = false; };
  }, [loadAttempt]);


  async function saveData(nextData) {
    if (savingRef.current) return false;
    savingRef.current = true;
    setSaving(true);
    setSaveError('');
    try {
      await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(nextData));
      setData(nextData);
      return true;
    } catch {
      setSaveError('Не удалось сохранить изменения. Попробуйте ещё раз.');
      return false;
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  }

  async function handleSave() {
    if (savingRef.current || !item) return;
    const fields = {
      name: item.name.trim(),
      shop: item.shop.trim(),
      job: item.job.trim(),
      onShift: item.onShift,
    };
    if (!fields.name || !fields.shop || !fields.job) {
      setSaveError('Заполните ФИО, цех и должность.');
      return;
    }
    let nextData;
    if (item.id) {
      nextData = data.map(row => row.id === item.id
        ? { ...fields, id: row.id }
        : row);
    } else {
      let id = String(Date.now());
      while (data.some(row => row.id === id)) id = String(Number(id) + 1);
      nextData = [...data, { ...fields, id }];
    }
    if (await saveData(nextData)) setItem(null);
  }

  async function handleDelete(id) {
    if (savingRef.current) return;
    const nextData = data.filter(row => row.id !== id);
    if (await saveData(nextData)) setRemove(null);
  }

  function startEdit(row) {
    setRemove(null);
    setSaveError('');
    setItem(row ? { ...row } : { ...EMPTY });
  }

  function closeForm() {
    setItem(null);
    setSaveError('');
  }

  useEffect(() => {
    if (!item) return;
    const back = BackHandler.addEventListener('hardwareBackPress', () => {
      if (!savingRef.current) closeForm();
      return true;
    });
    return () => back.remove();
  }, [item]);

  const swipe = React.useMemo(() => PanResponder.create({
    onMoveShouldSetPanResponder: (_, g) =>
      g.x0 < 45 && g.dx > 12 && g.dx > 2 * Math.abs(g.dy),
    onPanResponderRelease: (_, g) => {
      if (g.dx > 90 && !savingRef.current) closeForm();
    },
  }), []);

  if (data === null) {
    return (
      <View style={s.screen}>
        <View style={[s.page, s.loading]}>
          <Text style={s.title}>Завод / Кадры</Text>
          {loadError ? <>
            <Text style={s.error} accessibilityRole="alert">{loadError}</Text>
            <Button title="Повторить" onPress={() => {
              setLoadError('');
              setLoadAttempt(n => n + 1);
            }}/>
          </> : <>
            <ActivityIndicator color="#08766b"/>
            <Text style={s.info}>Загрузка данных…</Text>
          </>}
        </View>
      </View>
    );
  }


  const visibleRows = data
    .filter(row => (!shop || row.shop === shop) &&
      row.name.toLowerCase().includes(q.trim().toLowerCase()))
    .sort((a, b) => (sort === 'asc' ? 1 : -1) * a.name.localeCompare(b.name, 'ru'));

  const shops = ['', ...[...new Set([...data.map(row => row.shop), ...(shop ? [shop] : [])])]
    .sort((a, b) => a.localeCompare(b, 'ru'))];

  const header = (
    <View style={s.header}>
      <Text style={s.title}>Завод / Кадры</Text>
      {saving && <Text style={s.info} accessibilityLiveRegion="polite">Сохранение…</Text>}
      {!!saveError && <Text style={s.error} accessibilityRole="alert">{saveError}</Text>}
      {item ? (
        <View style={s.card}>
          <Text style={s.name}>{item.id ? 'Карточка сотрудника' : 'Новый сотрудник'}</Text>
          {Object.entries({ name: 'ФИО', shop: 'Цех', job: 'Должность' }).map(([field, label]) =>
            <View key={field} style={s.field}>
              <Text style={s.label}>{label}</Text>
              <TextInput
                style={s.input}
                placeholder={label}
                accessibilityLabel={label}
                maxLength={100}
                value={item[field]}
                editable={!saving}
                onChangeText={value => setItem(previous => ({ ...previous, [field]: value }))}
              />
            </View>
          )}
          <View style={[s.line, {alignItems: 'center', justifyContent: 'space-between'}]}>
            <Text style={s.label}>На смене</Text>
            <Switch value={item.onShift} disabled={saving}
              accessibilityLabel="На смене"
              onValueChange={value => setItem(old => ({ ...old, onShift: value }))}/>
          </View>
          <Button title={saving ? 'Сохранение…' : 'Сохранить'} onPress={handleSave} disabled={saving}/>
          <Button title="Назад" onPress={closeForm} disabled={saving}/>
        </View>
      ) : <>
        <Button title="＋ Добавить сотрудника" onPress={() => startEdit(null)} disabled={saving}/>
        <TextInput
          style={s.input}
          accessibilityLabel="Поиск по ФИО"
          placeholder="Поиск по ФИО"
          value={q}
          editable={!saving}
          onChangeText={value => { setQuery(value); setRemove(null); }}
        />
        <Text style={s.label}>Подразделение</Text>
        <View style={s.line}>
          {shops.map(value => (
            <Button key={value} title={(value === shop ? '✓ ' : '') + (value || 'Все')}
              onPress={() => { setShop(value); setRemove(null); }} disabled={saving}/>
          ))}
        </View>
        <Text style={s.label}>Сортировка по ФИО</Text>
        <View style={s.line}>
          <Button title={(sort === 'asc' ? '✓ ' : '') + 'А–Я'}
            onPress={() => setSort('asc')} disabled={saving}/>
          <Button title={(sort === 'desc' ? '✓ ' : '') + 'Я–А'}
            onPress={() => setSort('desc')} disabled={saving}/>
        </View>
        <Text style={s.info}>Найдено записей · {visibleRows.length} из {data.length}</Text>
        <Button title="Сбросить фильтры" disabled={saving}
          onPress={() => { setQuery(''); setShop(''); setSort('asc'); setRemove(null); }}/>
      </>}
    </View>
  );

  return (
    <View style={[s.screen, item && {touchAction: 'pan-y'}]}
      {...(item ? swipe.panHandlers : {})}>
      <FlatList
        style={s.list}
        contentContainerStyle={s.page}
        data={item ? [] : visibleRows}
        keyExtractor={row => row.id}
        keyboardShouldPersistTaps="handled"
        ListHeaderComponent={header}
        ListHeaderComponentStyle={s.headerSpace}
        ItemSeparatorComponent={() => <View style={s.separator}/>}
        ListEmptyComponent={!item ? (
          <Text style={s.info}>{data.length === 0
            ? 'Справочник пуст. Добавьте сотрудника.'
            : 'Нет записей по выбранным условиям.'}</Text>
        ) : null}
        renderItem={({ item: row }) => (
          <View style={s.card}>
            <Pressable onPress={() => startEdit(row)}
              disabled={saving || remove === row.id}
              accessibilityRole="button" accessibilityLabel={row.name}>
              <Text style={s.name}>{row.name}</Text>
              <Text style={s.info}>{row.shop} · {row.job}</Text>
              <Text style={row.onShift ? s.active : s.info}>
                {row.onShift ? 'На смене' : 'Вне смены'}
              </Text>
            </Pressable>
            {remove === row.id ? <>
              <Text style={s.info}>Удалить запись с устройства?</Text>
              <View style={s.line}>
                <Button danger title={saving ? 'Сохранение…' : 'Да, удалить'}
                  onPress={() => handleDelete(row.id)} disabled={saving}/>
                <Button title="Отмена" onPress={() => setRemove(null)} disabled={saving}/>
              </View>
            </> : (
              <View style={s.line}>
                <Button title="Изменить" onPress={() => startEdit(row)} disabled={saving}/>
                <Button danger title="Удалить" onPress={() => {
                  setSaveError('');
                  setRemove(row.id);
                }} disabled={saving}/>
              </View>
            )}
          </View>
        )}
      />
    </View>
  );
}

const s = StyleSheet.create({
  active: { color: '#08766b', fontSize: 18, fontWeight: '700' },
  screen: { flex: 1, backgroundColor: '#eff4f6' },
  list: { flex: 1, maxWidth: 650, width: '100%', alignSelf: 'center' },
  page: { padding: 18, paddingTop: 34, paddingBottom: 28 },
  loading: { gap: 14, maxWidth: 650, width: '100%', alignSelf: 'center' },
  header: { gap: 9 },
  headerSpace: { marginBottom: 14 },
  separator: { height: 14 },
  title: { fontSize: 29, fontWeight: '700', color: '#102e41' },
  name: { fontSize: 22, fontWeight: '600', color: '#102e41' },
  info: { fontSize: 18, lineHeight: 26, color: '#284456' },
  label: { fontSize: 17, fontWeight: '600', color: '#284456' },
  field: { gap: 6 },
  error: { fontSize: 17, color: '#a43140' },
  card: { padding: 15, backgroundColor: 'white', borderRadius: 16, gap: 12 },
  input: { fontSize: 18, padding: 14, backgroundColor: 'white', borderWidth: 1,
    borderColor: '#ccd9de', borderRadius: 10, color: '#102e41' },
  button: { padding: 10, borderRadius: 9, backgroundColor: '#08766b', alignItems: 'center' },
  danger: { backgroundColor: '#a43140' },
  buttonText: { fontSize: 17, color: 'white', fontWeight: '600' },
  dimmed: { opacity: 0.5 },
  line: { flexDirection: 'row', flexWrap: 'wrap', gap: 7 },
});

registerRootComponent(App);
