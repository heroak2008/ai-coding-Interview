package com.interview.taskmanager.storage;

import com.interview.taskmanager.models.Task;
import com.interview.taskmanager.models.TaskStatus;
import org.springframework.stereotype.Component;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 内存任务存储层
 *
 * 提供所有 CRUD 操作。已完整实现，无需修改。
 */

/** 任务状态机：合法跃迁集合。done 为终态，不允许再次流转。 */
final class ValidTransitions {

    static final Map<TaskStatus, java.util.Set<TaskStatus>> TRANSITIONS = Map.of(
            TaskStatus.TODO, EnumSet.of(TaskStatus.IN_PROGRESS, TaskStatus.DONE),
            TaskStatus.IN_PROGRESS, EnumSet.of(TaskStatus.TODO, TaskStatus.DONE),
            TaskStatus.DONE, EnumSet.noneOf(TaskStatus.class)
    );

    private ValidTransitions() {
    }
}

@Component
public class TaskStore {

    private final Map<String, Task> tasks = new HashMap<>();

    /** 创建任务。id 自动生成，status 默认为 todo。 */
    public synchronized Task createTask(String title, String description) {
        Task task = Task.newTask(title, description == null ? "" : description);
        tasks.put(task.getId(), task);
        return task;
    }

    /** 根据 ID 获取任务，不存在返回 null。 */
    public synchronized Task getTask(String taskId) {
        return tasks.get(taskId);
    }

    /** 获取任务列表，可按状态过滤（传 null 返回全部）。 */
    public synchronized List<Task> listTasks(TaskStatus status) {
        List<Task> result = new ArrayList<>(tasks.values());
        if (status != null) {
            result.removeIf(task -> task.getStatus() != status);
        }
        return result;
    }

    /**
     * 更新任务状态。返回更新后的任务，不存在返回 null。
     *
     * 状态机约束见 {@link ValidTransitions}：非法跃迁（如 done → in_progress）
     * 抛出 IllegalArgumentException，由路由层捕获并转换为 409 响应；
     * 同状态幂等更新（如 todo → todo）合法。
     */
    public synchronized Task updateStatus(String taskId, TaskStatus status) {
        Task task = tasks.get(taskId);
        if (task == null) {
            return null;
        }
        task.setStatus(status);
        task.setUpdatedAt(OffsetDateTime.now(ZoneOffset.UTC));
        if (!canTransition(task.getStatus(), status)) {
            throw new IllegalArgumentException(
                    "illegal status transition: " + task.getStatus().value()
                            + " -> " + status.value());
        }
        return task;
    }

    /**
     * 更新任务内容（title / description，传 null 的字段保持不变）。
     *
     * 返回更新后的任务，不存在返回 null。updatedAt 自动刷新。
     */
    public synchronized Task updateTask(String taskId, String title, String description) {
        Task task = tasks.get(taskId);
        if (task == null) {
            return null;
        }
        if (title != null) {
            task.setTitle(title);
        }
        if (description != null) {
            task.setDescription(description);
        }
        task.setUpdatedAt(OffsetDateTime.now(ZoneOffset.UTC));
        return task;
    }

    /** 删除任务。返回 true 表示删除成功，false 表示任务不存在。 */
    public synchronized boolean deleteTask(String taskId) {
        return tasks.remove(taskId) != null;
    }

    /** 检查状态机跃迁是否合法。同状态幂等更新视为合法。 */
    static boolean canTransition(TaskStatus current, TaskStatus target) {
        if (current == target) {
            return true;
        }
        return ValidTransitions.TRANSITIONS.getOrDefault(current, java.util.Set.of()).contains(target);
    }

    /** 清空所有任务（测试支持）。 */
    public synchronized void flush() {
        tasks.clear();
    }
}
