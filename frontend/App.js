import { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { NavigationContainer, DarkTheme, DefaultTheme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { AuthContext } from './src/AuthContext';
import { ThemeProvider } from './src/Themecontext';
import { getItem, setItem, removeItem, KEYS } from './src/storage';
import { palettes } from './src/theme';
import { setGoogleKey } from './src/api';

import WelcomeScreen from './src/screens/WelcomeScreen';
import AuthScreen from './src/screens/AuthScreen';
import ApiKeyScreen from './src/screens/ApiKeyScreen';
import MainTabs from './src/MainTabs';
import InterviewScreen from './src/screens/InterviewScreen';
import ReportScreen from './src/screens/Reportscreen';

const Stack = createNativeStackNavigator();


const keyFor = (u) => `google_key_${String(u).replace(/[^A-Za-z0-9._-]/g, '_')}`;
const THEME_KEY = 'theme_mode';

export default function App() {
  const [ready, setReady] = useState(false);
  const [session, setSession] = useState({ token: null, username: null, apiKey: null });
  const [themeMode, setThemeMode] = useState('dark');

  useEffect(() => {
    (async () => {
      const [token, username, savedMode] = await Promise.all([
        getItem(KEYS.token),
        getItem(KEYS.username),
        getItem(THEME_KEY),
      ]);
      const apiKey = token && username ? await getItem(keyFor(username)) : null;
      setSession({ token, username, apiKey: apiKey || null });
      if (savedMode === 'light' || savedMode === 'dark') setThemeMode(savedMode);
      setReady(true);
    })();
  }, []);

  
  useEffect(() => {
    setGoogleKey(session.apiKey);
  }, [session.apiKey]);

  const changeMode = useCallback(async (m) => {
    setThemeMode(m);
    await setItem(THEME_KEY, m);
  }, []);

  const auth = useMemo(
    () => ({
      token: session.token,
      username: session.username,
      apiKey: session.apiKey,
      signIn: async (token, username) => {
        await setItem(KEYS.token, token);
        await setItem(KEYS.username, username);
        const apiKey = await getItem(keyFor(username)); 
        setSession({ token, username, apiKey: apiKey || null });
      },
      
      signOut: async (opts) => {
        const u = session.username;
        await removeItem(KEYS.token);
        await removeItem(KEYS.username);
        if (opts && opts.forget === true && u) await removeItem(keyFor(u));
        setSession({ token: null, username: null, apiKey: null });
      },
      
      removeApiKey: async () => {
        await removeItem(keyFor(session.username));
        setSession((s) => ({ ...s, apiKey: null }));
      },
      saveApiKey: async (key) => {
        await setItem(keyFor(session.username), key);
        setSession((s) => ({ ...s, apiKey: key }));
      },
    }),
    [session]
  );

  
  const effectiveMode = session.token ? themeMode : 'dark';
  const c = palettes[effectiveMode];
  const navTheme = useMemo(() => {
    const base = effectiveMode === 'dark' ? DarkTheme : DefaultTheme;
    return { ...base, colors: { ...base.colors, background: c.bg, card: c.bg, primary: c.violet, text: c.text, border: c.border } };
  }, [effectiveMode, c]);

  if (!ready) {
    return (
      <View style={{ flex: 1, backgroundColor: palettes.dark.bg, justifyContent: 'center' }}>
        <ActivityIndicator color={palettes.dark.violet} size="large" />
      </View>
    );
  }

  return (
    <SafeAreaProvider>
      <AuthContext.Provider value={auth}>
        <ThemeProvider mode={effectiveMode} setMode={changeMode}>
          <StatusBar style={effectiveMode === 'dark' ? 'light' : 'dark'} />
          <NavigationContainer theme={navTheme}>
            <Stack.Navigator screenOptions={{ headerShown: false, animation: 'slide_from_right' }}>
              {!session.token ? (
                <>
                  <Stack.Screen name="Welcome" component={WelcomeScreen} />
                  <Stack.Screen name="Auth" component={AuthScreen} />
                </>
              ) : !session.apiKey ? (
                <Stack.Screen name="ApiKey" component={ApiKeyScreen} />
              ) : (
                <>
                  <Stack.Screen name="Main" component={MainTabs} />
                  <Stack.Screen name="Interview" component={InterviewScreen} options={{ gestureEnabled: false }} />
                  <Stack.Screen name="Report" component={ReportScreen} options={{ gestureEnabled: false }} />
                </>
              )}
            </Stack.Navigator>
          </NavigationContainer>
        </ThemeProvider>
      </AuthContext.Provider>
    </SafeAreaProvider>
  );
}