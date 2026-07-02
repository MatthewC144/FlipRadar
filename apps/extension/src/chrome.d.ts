declare namespace chrome.runtime {
  interface MessageSender {}

  function sendMessage(message: unknown): Promise<unknown>;

  const onMessage: {
    addListener(
      listener: (
        message: any,
        sender: MessageSender,
        sendResponse: (response: any) => void,
      ) => boolean | void,
    ): void;
  };
}

declare namespace chrome.storage {
  namespace session {
    function get(
      key: string,
    ): Promise<Record<string, string | undefined>>;
  }
}
