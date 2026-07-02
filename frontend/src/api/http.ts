import axios from "axios";

export const http = axios.create({
  baseURL: "/api",
  // 后端热门冷启动 / B 站接口风控重试时偶尔会超 15s，这里放宽到 30s
  // 真正解决 popular 超时的关键在 popular_cache：热路径立即返回缓存，校验后台化
  timeout: 30000,
});

http.interceptors.response.use(
  (r) => r,
  (err) => {
    const msg = err?.response?.data?.detail || err?.message || "请求失败";
    return Promise.reject(new Error(msg));
  },
);