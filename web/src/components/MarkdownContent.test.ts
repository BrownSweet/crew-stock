import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import MarkdownContent from "./MarkdownContent.vue";

describe("MarkdownContent", () => {
  it("renders markdown and sanitizes raw html scripts", () => {
    const wrapper = mount(MarkdownContent, {
      props: { content: "# 张嘴简报\n\n- 要点一\n\n<script>alert(1)</script>" },
    });
    expect(wrapper.html()).toContain("<h1>张嘴简报</h1>");
    expect(wrapper.html()).toContain("<li>要点一</li>");
    expect(wrapper.html()).not.toContain("<script>");
  });
});
