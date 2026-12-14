import { Platform } from 'react-native';


const HOST = Platform.OS === 'android' ? '192.168.0.107' : 'localhost';

export const API_BASE_URL = `https://kaizen-96tz.onrender.com`;
