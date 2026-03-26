import { MongoClient, Db } from 'mongodb'

const MONGODB_URI = process.env.MONGODB_URI
const MONGODB_DB_NAME = process.env.MONGODB_DB_NAME || 'agenclaw_dev'

if (!MONGODB_URI) {
  throw new Error('MONGODB_URI environment variable is not defined')
}

const options = {
  serverMonitoringMode: 'poll' as const,
  maxIdleTimeMS: 60000,
}

let client: MongoClient

if (process.env.NODE_ENV === 'development') {
  const g = globalThis as typeof globalThis & { _mongoClient?: MongoClient }
  if (!g._mongoClient) g._mongoClient = new MongoClient(MONGODB_URI, options)
  client = g._mongoClient
} else {
  client = new MongoClient(MONGODB_URI, options)
}

export async function getDatabase(): Promise<Db> {
  return client.db(MONGODB_DB_NAME)
}
