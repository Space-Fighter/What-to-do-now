import * as BackgroundTask from 'expo-background-task';
import * as TaskManager from 'expo-task-manager';
import { sync } from './sync';

const { Success, Failed } = BackgroundTask.BackgroundTaskResult;

TaskManager.defineTask('sync', async () => {
  try {
    await sync();
    return Success;
  } catch {
    return Failed;
  }
});

export async function startBackgroundSync() {
  await BackgroundTask.registerTaskAsync('sync', {
    minimumInterval: 15,
  });
}
