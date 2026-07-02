import { createRouter, createWebHistory } from "vue-router";

const HomeView = () => import("@/views/HomeView.vue");
const MonitorView = () => import("@/views/MonitorView.vue");
const AboutView = () => import("@/views/AboutView.vue");
const NotFoundView = () => import("@/views/NotFoundView.vue");

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: HomeView },
    { path: "/monitor/:bvid", name: "monitor", component: MonitorView, props: true },
    { path: "/about", name: "about", component: AboutView },
    { path: "/:pathMatch(.*)*", name: "not-found", component: NotFoundView },
  ],
});