-- lsp
vim.lsp.enable({ "lua_ls", "tsc", "roslyn_ls", "nixd", "clangd" })
vim.diagnostic.config({ virtual_text = true })

vim.opt.completeopt = { "menuone", "noinsert", "popup", "fuzzy" }

vim.keymap.set("i", "<CR>", function()
    return vim.fn.pumvisible() == 1 and "<C-y>" or "<CR>"
end, { expr = true, desc = "Accept completion or insert newline" })


vim.api.nvim_create_autocmd("LspAttach", {
    callback = function(ev)
        local client = vim.lsp.get_client_by_id(ev.data.client_id)
        if client and client:supports_method("textDocument/completion") then
            vim.lsp.completion.enable(true, client.id, ev.buf, { autotrigger = true })
            vim.keymap.set("i", "<C-Space>", function()
                vim.lsp.completion.get()
            end, { buffer = ev.buf, desc = "Trigger LSP completion" })
        end
    end,
})
