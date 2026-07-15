import json
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Any, Optional

from config_manager import load_cache, load_config, save_cache, save_config
from message_sender import build_cache, build_default_message, get_topic, send_once


class MessagePusherApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("消息推送工具")
        self.geometry("980x720")
        self.minsize(900, 640)

        self.config_data = load_config()
        self.cache_data = load_cache()
        self.config_vars: dict[str, tk.Variable] = {}

        self._build_window()
        self._load_send_defaults()
        self._show_last_send()

    def _build_window(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.send_tab = ttk.Frame(notebook)
        self.config_tab = ttk.Frame(notebook)
        notebook.add(self.send_tab, text="发送")
        notebook.add(self.config_tab, text="配置")

        self._build_send_tab()
        self._build_config_tab()

    def _build_send_tab(self) -> None:
        self.send_tab.columnconfigure(0, weight=1)
        self.send_tab.columnconfigure(1, weight=1)
        self.send_tab.rowconfigure(1, weight=1)

        top_frame = ttk.Frame(self.send_tab)
        top_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        top_frame.columnconfigure(3, weight=1)

        ttk.Label(top_frame, text="发送类型").grid(row=0, column=0, sticky="w")
        self.send_target_var = tk.StringVar(value=self.config_data["push_target"])
        target_box = ttk.Combobox(
            top_frame,
            textvariable=self.send_target_var,
            values=("mqtt", "kafka"),
            state="readonly",
            width=12,
        )
        target_box.grid(row=0, column=1, sticky="w", padx=(8, 24))
        target_box.bind("<<ComboboxSelected>>", lambda _event: self._update_current_topic())

        ttk.Label(top_frame, text="Topic").grid(row=0, column=2, sticky="w")
        self.current_topic_var = tk.StringVar()
        ttk.Label(top_frame, textvariable=self.current_topic_var).grid(
            row=0,
            column=3,
            sticky="w",
            padx=(8, 0),
        )

        editor_frame = ttk.LabelFrame(self.send_tab, text="发送内容 JSON")
        editor_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        editor_frame.rowconfigure(0, weight=1)
        editor_frame.columnconfigure(0, weight=1)

        self.message_text = tk.Text(editor_frame, wrap=tk.WORD, undo=True)
        self.message_text.grid(row=0, column=0, sticky="nsew")
        message_scroll = ttk.Scrollbar(editor_frame, command=self.message_text.yview)
        message_scroll.grid(row=0, column=1, sticky="ns")
        self.message_text.configure(yscrollcommand=message_scroll.set)

        action_frame = ttk.Frame(editor_frame)
        action_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Button(action_frame, text="发送", command=self._send_message).pack(side=tk.LEFT)
        ttk.Button(action_frame, text="格式化 JSON", command=self._format_message).pack(
            side=tk.LEFT,
            padx=8,
        )
        ttk.Button(action_frame, text="载入上次内容", command=self._load_last_message).pack(
            side=tk.LEFT,
        )
        ttk.Button(action_frame, text="重新读取配置", command=self._reload_config).pack(
            side=tk.LEFT,
            padx=8,
        )

        last_frame = ttk.LabelFrame(self.send_tab, text="上次发送")
        last_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        last_frame.columnconfigure(1, weight=1)
        last_frame.rowconfigure(5, weight=1)

        self.last_time_var = tk.StringVar()
        self.last_target_var = tk.StringVar()
        self.last_topic_var = tk.StringVar()
        self.last_result_var = tk.StringVar()
        self.last_detail_var = tk.StringVar()

        self._add_readonly_line(last_frame, "时间", self.last_time_var, 0)
        self._add_readonly_line(last_frame, "类型", self.last_target_var, 1)
        self._add_readonly_line(last_frame, "Topic", self.last_topic_var, 2)
        self._add_readonly_line(last_frame, "结果", self.last_result_var, 3)
        self._add_readonly_line(last_frame, "详情", self.last_detail_var, 4)

        self.last_message_text = tk.Text(last_frame, height=12, wrap=tk.WORD)
        self.last_message_text.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        last_scroll = ttk.Scrollbar(last_frame, command=self.last_message_text.yview)
        last_scroll.grid(row=5, column=2, sticky="ns", pady=(8, 0))
        self.last_message_text.configure(yscrollcommand=last_scroll.set, state=tk.DISABLED)

        self._update_current_topic()

    def _build_config_tab(self) -> None:
        self.config_tab.columnconfigure(0, weight=1)

        canvas = tk.Canvas(self.config_tab, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.config_tab, orient=tk.VERTICAL, command=canvas.yview)
        content = ttk.Frame(canvas)

        content.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.config_tab.rowconfigure(0, weight=1)

        row = 0
        row = self._add_section(content, "基础配置", row)
        row = self._add_combobox(content, "发送目标", "push_target", row, ("mqtt", "kafka"))
        row = self._add_entry(content, "发送次数", "message_count", row)
        row = self._add_entry(content, "发送间隔秒", "send_interval_seconds", row)
        row = self._add_entry(content, "消息名称前缀", "message.name_prefix", row)

        row = self._add_section(content, "Kafka 配置", row)
        row = self._add_entry(content, "服务地址，多个用英文逗号分隔", "kafka.bootstrap_servers", row)
        row = self._add_entry(content, "Topic", "kafka.topic", row)
        row = self._add_entry(content, "Key 前缀", "kafka.key_prefix", row)
        row = self._add_entry(content, "重试次数", "kafka.retries", row)
        row = self._add_entry(content, "Acks", "kafka.acks", row)
        row = self._add_entry(content, "发送超时秒", "kafka.send_timeout_seconds", row)

        row = self._add_section(content, "MQTT 配置", row)
        row = self._add_entry(content, "Host", "mqtt.host", row)
        row = self._add_entry(content, "Port", "mqtt.port", row)
        row = self._add_entry(content, "Topic", "mqtt.topic", row)
        row = self._add_entry(content, "Client ID", "mqtt.client_id", row)
        row = self._add_entry(content, "Username", "mqtt.username", row)
        row = self._add_entry(content, "Password", "mqtt.password", row, show="*")
        row = self._add_checkbutton(content, "使用 TLS", "mqtt.use_tls", row)
        row = self._add_entry(content, "QoS", "mqtt.qos", row)
        row = self._add_checkbutton(content, "Retain", "mqtt.retain", row)
        row = self._add_entry(content, "Keepalive", "mqtt.keepalive", row)

        button_frame = ttk.Frame(content)
        button_frame.grid(row=row, column=0, columnspan=2, sticky="ew", pady=16)
        ttk.Button(button_frame, text="保存配置", command=self._save_config).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="重新加载配置", command=self._reload_config).pack(
            side=tk.LEFT,
            padx=8,
        )

    def _add_readonly_line(
        self,
        parent: ttk.Frame,
        label: str,
        variable: tk.StringVar,
        row: int,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        ttk.Label(parent, textvariable=variable).grid(row=row, column=1, sticky="w", pady=3)

    def _add_section(self, parent: ttk.Frame, title: str, row: int) -> int:
        label = ttk.Label(parent, text=title, font=("", 13, "bold"))
        label.grid(row=row, column=0, columnspan=2, sticky="w", pady=(14, 6))
        return row + 1

    def _add_entry(
        self,
        parent: ttk.Frame,
        label: str,
        key: str,
        row: int,
        show: Optional[str] = None,
    ) -> int:
        variable = tk.StringVar(value=self._stringify_config_value(key))
        self.config_vars[key] = variable

        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
        entry = ttk.Entry(parent, textvariable=variable, show=show, width=60)
        entry.grid(row=row, column=1, sticky="ew", pady=4)
        parent.columnconfigure(1, weight=1)
        return row + 1

    def _add_combobox(
        self,
        parent: ttk.Frame,
        label: str,
        key: str,
        row: int,
        values: tuple[str, ...],
    ) -> int:
        variable = tk.StringVar(value=self._stringify_config_value(key))
        self.config_vars[key] = variable

        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
        box = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        box.grid(row=row, column=1, sticky="w", pady=4)
        return row + 1

    def _add_checkbutton(self, parent: ttk.Frame, label: str, key: str, row: int) -> int:
        variable = tk.BooleanVar(value=bool(self._get_config_value(key)))
        self.config_vars[key] = variable

        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
        ttk.Checkbutton(parent, variable=variable).grid(row=row, column=1, sticky="w", pady=4)
        return row + 1

    def _stringify_config_value(self, key: str) -> str:
        value = self._get_config_value(key)
        if value is None:
            return ""
        if isinstance(value, list):
            return ", ".join(str(item) for item in value)
        return str(value)

    def _get_config_value(self, key: str) -> Any:
        value: Any = self.config_data
        for part in key.split("."):
            value = value[part]
        return value

    def _set_config_value(self, config: dict[str, Any], key: str, value: Any) -> None:
        target = config
        parts = key.split(".")
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = value

    def _collect_config_from_form(self) -> dict[str, Any]:
        config = json.loads(json.dumps(self.config_data, ensure_ascii=False))

        self._set_config_value(config, "push_target", self.config_vars["push_target"].get())
        self._set_config_value(config, "message_count", int(self.config_vars["message_count"].get()))
        self._set_config_value(
            config,
            "send_interval_seconds",
            float(self.config_vars["send_interval_seconds"].get()),
        )
        self._set_config_value(config, "message.name_prefix", self.config_vars["message.name_prefix"].get())

        bootstrap_servers = [
            item.strip()
            for item in self.config_vars["kafka.bootstrap_servers"].get().split(",")
            if item.strip()
        ]
        self._set_config_value(config, "kafka.bootstrap_servers", bootstrap_servers)
        self._set_config_value(config, "kafka.topic", self.config_vars["kafka.topic"].get())
        self._set_config_value(config, "kafka.key_prefix", self.config_vars["kafka.key_prefix"].get())
        self._set_config_value(config, "kafka.retries", int(self.config_vars["kafka.retries"].get()))
        self._set_config_value(config, "kafka.acks", self.config_vars["kafka.acks"].get())
        self._set_config_value(
            config,
            "kafka.send_timeout_seconds",
            int(self.config_vars["kafka.send_timeout_seconds"].get()),
        )

        self._set_config_value(config, "mqtt.host", self.config_vars["mqtt.host"].get())
        self._set_config_value(config, "mqtt.port", int(self.config_vars["mqtt.port"].get()))
        self._set_config_value(config, "mqtt.topic", self.config_vars["mqtt.topic"].get())
        self._set_config_value(config, "mqtt.client_id", self.config_vars["mqtt.client_id"].get())
        self._set_config_value(config, "mqtt.username", self.config_vars["mqtt.username"].get() or None)
        self._set_config_value(config, "mqtt.password", self.config_vars["mqtt.password"].get() or None)
        self._set_config_value(config, "mqtt.use_tls", self.config_vars["mqtt.use_tls"].get())
        self._set_config_value(config, "mqtt.qos", int(self.config_vars["mqtt.qos"].get()))
        self._set_config_value(config, "mqtt.retain", self.config_vars["mqtt.retain"].get())
        self._set_config_value(config, "mqtt.keepalive", int(self.config_vars["mqtt.keepalive"].get()))

        return config

    def _load_send_defaults(self) -> None:
        last_message = self.cache_data.get("last_message") or build_default_message(1, self.config_data)
        self._set_message_text(last_message)

    def _set_message_text(self, message: dict[str, Any]) -> None:
        self.message_text.delete("1.0", tk.END)
        self.message_text.insert(tk.END, json.dumps(message, ensure_ascii=False, indent=2))

    def _set_last_message_text(self, message: dict[str, Any]) -> None:
        self.last_message_text.configure(state=tk.NORMAL)
        self.last_message_text.delete("1.0", tk.END)
        self.last_message_text.insert(tk.END, json.dumps(message, ensure_ascii=False, indent=2))
        self.last_message_text.configure(state=tk.DISABLED)

    def _show_last_send(self) -> None:
        self.last_time_var.set(self.cache_data.get("last_send_time", ""))
        self.last_target_var.set(self.cache_data.get("last_target", ""))
        self.last_topic_var.set(self.cache_data.get("last_topic", ""))
        self.last_result_var.set(self.cache_data.get("last_result", ""))
        self.last_detail_var.set(self.cache_data.get("last_detail", ""))
        self._set_last_message_text(self.cache_data.get("last_message") or {})

    def _update_current_topic(self) -> None:
        target = self.send_target_var.get()
        try:
            self.current_topic_var.set(get_topic(target, self.config_data))
        except Exception as error:
            self.current_topic_var.set(str(error))

    def _format_message(self) -> None:
        try:
            message = json.loads(self.message_text.get("1.0", tk.END))
        except json.JSONDecodeError as error:
            messagebox.showerror("JSON 格式错误", str(error))
            return

        self._set_message_text(message)

    def _load_last_message(self) -> None:
        last_message = self.cache_data.get("last_message")
        if not last_message:
            messagebox.showinfo("提示", "还没有上次发送内容")
            return

        self._set_message_text(last_message)

    def _send_message(self) -> None:
        target = self.send_target_var.get()

        try:
            message = json.loads(self.message_text.get("1.0", tk.END))
            if not isinstance(message, dict):
                raise ValueError("发送内容必须是 JSON 对象")

            result = send_once(target, message, self.config_data)
            self.cache_data = build_cache(target, message, result)
            save_cache(self.cache_data)
            self._show_last_send()

            if result["success"]:
                messagebox.showinfo("发送成功", result["detail"])
            else:
                messagebox.showerror("发送失败", result["detail"])
        except Exception as error:
            topic = ""
            try:
                topic = get_topic(target, self.config_data)
            except Exception:
                pass

            raw_message = self.message_text.get("1.0", tk.END).strip()
            try:
                failed_message = json.loads(raw_message) if raw_message else {}
            except json.JSONDecodeError:
                failed_message = {"raw": raw_message}

            self.cache_data = {
                "last_send_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "last_target": target,
                "last_topic": topic,
                "last_message": failed_message,
                "last_result": "failed",
                "last_detail": str(error),
            }
            save_cache(self.cache_data)
            self.cache_data = load_cache()
            self._show_last_send()
            messagebox.showerror("发送失败", str(error))

    def _save_config(self) -> None:
        try:
            self.config_data = self._collect_config_from_form()
            save_config(self.config_data)
            self.send_target_var.set(self.config_data["push_target"])
            self._update_current_topic()
            messagebox.showinfo("保存成功", "配置已保存")
        except Exception as error:
            messagebox.showerror("保存失败", str(error))

    def _reload_config(self) -> None:
        self.config_data = load_config()
        self.cache_data = load_cache()
        self.config_vars.clear()

        for widget in self.config_tab.winfo_children():
            widget.destroy()

        self._build_config_tab()
        self.send_target_var.set(self.config_data["push_target"])
        self._update_current_topic()
        self._show_last_send()
        messagebox.showinfo("重新加载", "配置已重新读取")


def main() -> None:
    app = MessagePusherApp()
    app.mainloop()


if __name__ == "__main__":
    main()
