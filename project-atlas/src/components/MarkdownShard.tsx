import ReactMarkdown from 'react-markdown'
import rehypeSanitize from 'rehype-sanitize'
import remarkGfm from 'remark-gfm'

type MarkdownShardProps = {
  markdown: string
}

function isExternalHref(href: string | undefined) {
  if (!href) return false
  return /^https?:\/\//i.test(href)
}

export default function MarkdownShard(props: MarkdownShardProps) {
  return (
    <div className="max-w-none">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeSanitize]}
        components={{
          h1({ children, ...rest }) {
            return (
              <h1 className="text-xl font-semibold text-white/90" {...rest}>
                {children}
              </h1>
            )
          },
          h2({ children, ...rest }) {
            return (
              <h2 className="mt-6 text-lg font-semibold text-white/85" {...rest}>
                {children}
              </h2>
            )
          },
          h3({ children, ...rest }) {
            return (
              <h3 className="mt-5 text-sm font-semibold tracking-wide text-white/80" {...rest}>
                {children}
              </h3>
            )
          },
          p({ children, ...rest }) {
            return (
              <p className="mt-3 text-sm leading-relaxed text-white/70" {...rest}>
                {children}
              </p>
            )
          },
          ul({ children, ...rest }) {
            return (
              <ul
                className="mt-3 list-disc space-y-1 pl-5 text-sm leading-relaxed text-white/70"
                {...rest}
              >
                {children}
              </ul>
            )
          },
          ol({ children, ...rest }) {
            return (
              <ol
                className="mt-3 list-decimal space-y-1 pl-5 text-sm leading-relaxed text-white/70"
                {...rest}
              >
                {children}
              </ol>
            )
          },
          li({ children, ...rest }) {
            return (
              <li className="text-sm leading-relaxed text-white/70" {...rest}>
                {children}
              </li>
            )
          },
          blockquote({ children, ...rest }) {
            return (
              <blockquote
                className="mt-3 border-l-2 border-cyan/30 pl-3 text-sm text-white/65"
                {...rest}
              >
                {children}
              </blockquote>
            )
          },
          hr({ ...rest }) {
            return <hr className="my-4 border-white/10" {...rest} />
          },
          code({ className, children, ...rest }) {
            const hasLanguage = Boolean(className)

            if (hasLanguage) {
              return (
                <code className={className} {...rest}>
                  {children}
                </code>
              )
            }

            return (
              <code
                className="rounded-md border border-white/10 bg-black/30 px-1 py-0.5 font-mono text-xs text-white/80"
                {...rest}
              >
                {children}
              </code>
            )
          },
          pre({ children, ...rest }) {
            return (
              <pre
                className="mt-3 overflow-x-auto rounded-lg border border-white/10 bg-black/30 p-3 text-xs text-white/80"
                {...rest}
              >
                {children}
              </pre>
            )
          },
          table({ children, ...rest }) {
            return (
              <div className="mt-3 overflow-x-auto">
                <table
                  className="min-w-[520px] w-full border-separate border-spacing-0"
                  {...rest}
                >
                  {children}
                </table>
              </div>
            )
          },
          th({ children, ...rest }) {
            return (
              <th
                className="bg-white/5 px-3 py-2 text-left text-xs font-semibold tracking-wider text-white/70"
                {...rest}
              >
                {children}
              </th>
            )
          },
          td({ children, ...rest }) {
            return (
              <td className="border-t border-white/10 px-3 py-2 text-sm text-white/70" {...rest}>
                {children}
              </td>
            )
          },
          a({ href, children, ...rest }) {
            const external = isExternalHref(href)
            return (
              <a
                href={href}
                target={external ? '_blank' : undefined}
                rel={external ? 'noopener noreferrer' : undefined}
                className="text-cyan hover:underline"
                {...rest}
              >
                {children}
              </a>
            )
          },
          strong({ children, ...rest }) {
            return (
              <strong className="font-semibold text-white/90" {...rest}>
                {children}
              </strong>
            )
          },
        }}
      >
        {props.markdown}
      </ReactMarkdown>
    </div>
  )
}
